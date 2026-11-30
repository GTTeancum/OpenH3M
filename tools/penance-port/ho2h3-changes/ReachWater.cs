// Reach water shader values -> the Halo 3 water program.
// A Reach water shader (Halo Online template with a ninth "reach_compatibility" option other than disabled) is shaded by
// Reach's own pixel code in ElDewrito / MCC. Original Halo 3 has only its own water program, whose formulas differ, so
// Reach's numbers copied across unchanged give a different surface (Penance's pool: opaque, flat and dark). Both
// programs were read side by side (HaloShaderGenerator water_shading.fx = Halo 3, water_shading_reach.fx = Reach):
//
//   transparency through the water
//     Reach  2^(-murkiness * vertical depth) * saturate(extinct_distance / eye distance)
//     Halo 3 e^(-murkiness * depth) * saturate(1 - eye distance / extinct_distance),
//            depth = lerp(path length, vertical depth, refraction_depth_dominant_ratio)
//     -> water_murkiness * ln 2 and refraction_depth_dominant_ratio = 1 are exact. The distance terms are different
//        curves (Reach: clear out to the extinct distance, then 1/d; Halo 3: linear to zero AT that distance, which is
//        why the pool went opaque from the walkways): refraction_extinct_distance * 16/3, the least-squares fit of
//        1 - d/(k E) to min(1, E/d) over 0 .. 2 E.
//   wave slopes (ripples)
//     Reach  (main + aux + detail * steepness) * slope_scaler, each slope = texel * 2 - 1
//     Halo 3 main * hs + aux * hsa + detail * steepness, each slope = (texel - 0.5) * slope_range,
//            hs = sqrt(shape.r * wave_height), hsa = sqrt(shape.r * wave_height_aux)
//     -> slope_range_x = slope_range_y = 2 * slope_scaler (Halo 3's value for these was 0: no ripples at all), and, only
//        when the shader displaces no vertices (all displacement ranges 0, so wave heights do nothing else),
//        wave_height = wave_height_aux = 1 / mean(shape.r), which makes hs = hsa = 1 on average.
//   fresnel
//     Reach  saturate(c * (dark_spot - cos)^2)          Halo 3  c + (1 - c) * (1 - cos)^2.5
//     -> fresnel_coefficient = c * (dark_spot - 1)^2 matches straight-down viewing exactly. At grazing angles Halo 3's
//        curve always rises to full reflection; no value changes that (NOT convertible without Reach's shader code).
//   reflection brightness
//     Reach's path multiplies the static cube map by 256 before reflection_coefficient; and because Halo 3's fresnel is
//     several times larger at every angle but straight down (test t5: the pool drew as white foil), the coefficient is
//     also scaled by mean Reach fresnel / mean Halo 3 fresnel so the reflected light matches on average:
//     reflection_coefficient * 256 * ratio.
//   lightmap term on the water colour and foam
//     Reach  1 + saturate(lightmap)                     Halo 3  saturate(lightmap)
//     -> the water's lightmap texcoords are pointed at a full-white texel (LightmapBake.cs) and watercolor_coefficient is
//        multiplied by 1 + the mean lightmap value the water had (LightmapGain), so a dark cave does not black out the pool.
//   edge transparency
//     Reach option from_shape_texture_alpha has no Halo 3 option; Halo 3's "paint" takes it from the colour texture's
//     alpha. The stock template with paint is chosen in the map cfg (template line); the value difference is logged.
// Reach-only controls with no Halo 3 input (logged, not applied): normal_variation_tweak, foam_coefficient, foam_cut,
// texture transforms on the colour and shape textures.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using TagTool.Bitmaps;
using TagTool.Bitmaps.Utils;
using TagTool.Cache;
using TagTool.Tags.Definitions;

namespace Ho2H3
{
    public static class ReachWater
    {
        // 1 + mean saturate(lightmap coefficient 0) the water surface had, per water shader tag name (LightmapBake)
        public static readonly Dictionary<string, float> LightmapGain = new Dictionary<string, float>(StringComparer.OrdinalIgnoreCase);
        const float ExtinctFit = 16f / 3f;

        public static bool Applies(string type, string hoTemplateName)
        {
            if (type != "water" || Environment.GetEnvironmentVariable("HO2H3_REACH_WATER") == "off") return false;
            var opts = Path.GetFileName(hoTemplateName.Replace('\\', '/')).Split(new[] { '_' }, StringSplitOptions.RemoveEmptyEntries);
            return opts.Length >= 9 && opts[8] != "0";
        }

        public static void Translate(GameCache ho, Stream hoStream, string where, string tagName, List<string> hoReal, List<RenderMethod.RenderMethodPostprocessBlock.RealConstant> src,
            List<string> hoTex, List<RenderMethod.RenderMethodPostprocessBlock.TextureConstant> srcTex, List<string> h3Real, List<RenderMethod.RenderMethodPostprocessBlock.RealConstant> dst, List<string> log)
        {
            float? S(string n) { int i = hoReal.IndexOf(n); return i >= 0 && i < src.Count ? src[i].Arg0 : (float?)null; }
            var notes = new List<string>();
            void Set(string n, float v, string why) { int i = h3Real.IndexOf(n); if (i < 0 || i >= dst.Count) { notes.Add($"{n} not in the Halo 3 template"); return; } float old = dst[i].Arg0; dst[i] = new RenderMethod.RenderMethodPostprocessBlock.RealConstant { Arg0 = v, Arg1 = v, Arg2 = v, Arg3 = v }; notes.Add($"{n} {old:0.####} -> {v:0.####} ({why})"); }

            // shape texture: mean red (wave height scale) and alpha (Reach's edge transparency)
            float shapeR = 1, shapeA = 1; bool shape = false;
            int ti = hoTex.IndexOf("global_shape_texture");
            if (ti >= 0 && ti < srcTex.Count && srcTex[ti].Bitmap != null)
                try
                {
                    var b = ho.Deserialize<Bitmap>(hoStream, srcTex[ti].Bitmap); var im = b.Images[0];
                    var data = ho.ResourceCache.GetBitmapTextureInteropResource(b.HardwareTextures[0]).Texture.Definition.PrimaryResourceData.Data;
                    var bgra = BitmapDecoder.DecodeBitmap(data, im.Format, im.Width, im.Height); int n = im.Width * im.Height; double r = 0, a = 0;
                    for (int k = 0; k < n; k++) { r += bgra[k * 4 + 2]; a += bgra[k * 4 + 3]; }
                    shapeR = (float)(r / n / 255.0); shapeA = (float)(a / n / 255.0); shape = true;
                }
                catch (Exception ex) { notes.Add("shape texture not readable: " + ex.Message); }

            if (S("slope_scaler") is float ss) { Set("slope_range_x", 2 * ss, "2 x slope_scaler"); Set("slope_range_y", 2 * ss, "2 x slope_scaler"); }
            bool displaces = new[] { "displacement_range_x", "displacement_range_y", "displacement_range_z" }.Any(n => (S(n) ?? 0) != 0);
            if (!displaces && shape && shapeR > 0.01f) { Set("wave_height", 1 / shapeR, $"1 / mean shape red {shapeR:0.###}"); Set("wave_height_aux", 1 / shapeR, "same"); }
            else if (displaces) notes.Add("wave heights kept (the shader displaces vertices)");
            if (S("water_murkiness") is float m) Set("water_murkiness", m * (float)Math.Log(2), "x ln 2");
            Set("refraction_depth_dominant_ratio", 1, "Reach uses vertical depth");
            if (S("refraction_extinct_distance") is float e) Set("refraction_extinct_distance", e * ExtinctFit, $"x {ExtinctFit} least-squares fit of the two distance curves");
            float fresnelRatio = 1;
            if (S("fresnel_coefficient") is float fc)
            {
                float ds = S("fresnel_dark_spot") ?? 1; float r0 = Math.Clamp(fc * (ds - 1) * (ds - 1), 0, 1);
                Set("fresnel_coefficient", r0, "value at straight-down viewing");
                // mean fresnel over view angles (uniform in cos): Reach c * ((ds)^3 - (ds - 1)^3) / 3, Halo 3 r0 + (1 - r0) / 3.5
                float reach = fc * (ds * ds * ds - (ds - 1) * (ds - 1) * (ds - 1)) / 3, h3 = r0 + (1 - r0) / 3.5f;
                fresnelRatio = Math.Clamp(reach / h3, 0, 1);
            }
            if (S("reflection_coefficient") is float rc) Set("reflection_coefficient", rc * 256 * fresnelRatio, $"x 256 (Reach scales the static cube map) x {fresnelRatio:0.####} (mean Reach fresnel / mean Halo 3 fresnel, so the reflected light matches on average)");
            if (LightmapGain.TryGetValue(tagName, out float gain) && S("watercolor_coefficient") is float wc) Set("watercolor_coefficient", wc * gain, $"x {gain:0.###} = 1 + mean lightmap value on this water");
            foreach (var n in new[] { "normal_variation_tweak", "foam_coefficient", "foam_cut" }) if (S(n) is float v) notes.Add($"{n} {v:0.###} has no Halo 3 input");
            foreach (var n in new[] { "watercolor_texture", "global_shape_texture" }) { int i = hoReal.IndexOf(n); if (i >= 0 && i < src.Count && (src[i].Arg0 != 1 || src[i].Arg1 != 1 || src[i].Arg2 != 0 || src[i].Arg3 != 0)) notes.Add($"{n} transform {src[i].Arg0} {src[i].Arg1} {src[i].Arg2} {src[i].Arg3} is not identity; Halo 3 samples it untransformed"); }
            if (shape) notes.Add($"shape texture alpha mean {shapeA:0.###} (Reach's edge transparency); Halo 3 paint takes the colour texture's alpha");
            log.Add($"shader: {where} Reach water translated for the Halo 3 water program: " + string.Join("; ", notes));
        }
    }
}
