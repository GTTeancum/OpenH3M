// teamcolor <360 map>...: retail templates whose albedo option is a change-colour one (two_change_color _3_, four_change_color
// _4_), with the vertex types their vertex shader supports for the first two entry points, and the shaders that use them
using System; using System.IO; using System.Linq; using System.Collections.Generic;
using TagTool.Cache; using TagTool.Tags.Definitions;
namespace Ho2H3 { static class TeamColorProbe { public static int Run(string[] a) {
  char bs = (char)92;
  foreach (var map in a.Skip(1)) {
    var c = GameCache.Open(new FileInfo(map)); using var s = c.OpenCacheRead();
    var users = new Dictionary<string, List<string>>();
    foreach (var t in c.TagCache.NonNull().Where(t => t.IsInGroup("rmsh"))) {
      try { var rm = (RenderMethod)c.Deserialize(s, t); var tp = rm.ShaderProperties[0].Template?.Name ?? "";
        var n = tp.Split(bs).Last(); if (n.StartsWith("_3_") || n.StartsWith("_4_")) { if (!users.ContainsKey(tp)) users[tp] = new List<string>(); users[tp].Add(t.Name); } } catch { }
    }
    foreach (var kv in users) {
      var tt = c.TagCache.NonNull().First(x => x.IsInGroup("rmt2") && x.Name == kv.Key);
      var rt = c.Deserialize<RenderMethodTemplate>(s, tt);
      var vs = c.Deserialize<VertexShader>(s, rt.VertexShader);
      var types = new List<string>();
      for (int e = 0; e < Math.Min(2, vs.EntryPoints.Count); e++) { var ep = vs.EntryPoints[e];
        for (int v = 0; v < ep.SupportedVertexTypes.Count; v++) if (ep.SupportedVertexTypes[v].Count > 0) types.Add("e" + e + ":" + (TagTool.Geometry.VertexType)v); }
      Console.WriteLine(Path.GetFileName(map) + " " + kv.Key.Split(bs).Last() + " vtx[" + string.Join(",", types) + "] used by " + string.Join("; ", kv.Value.Take(4)) + (kv.Value.Count > 4 ? " (+" + (kv.Value.Count - 4) + ")" : ""));
    }
  } return 0; } } }
