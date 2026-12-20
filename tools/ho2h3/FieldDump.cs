// fielddump <360 map or pak> <group> <tag name> [max list items]: a tag's fields as TagTool reads them (reflection, nested
// structures and lists, tag references by name). Impact 2026-12-04: reading Void's lighting (scenario, sky render model).
using System; using System.Collections; using System.IO; using System.Linq; using System.Reflection;
using TagTool.Cache;
namespace Ho2H3 { static class FieldDump {
  static int maxItems = 8;
  public static int Run(string[] a) {
    var c = Program.OpenPak(a[1]); if (a.Length > 4) maxItems = int.Parse(a[4]);
    using var s = Program.OpenStream(c);
    if (a[3].StartsWith("~")) {   // ~text: list the group's tag names containing text
      foreach (var x in c.TagCache.NonNull().Where(x => x.IsInGroup(a[2]) && x.Name != null && x.Name.Contains(a[3].Substring(1)))) Console.WriteLine(x.Name);
      return 0; }
    if (a[3] == "*") {   // *: every tag of the group, each line prefixed with its index (for maps whose names TagTool misreads)
      foreach (var x in c.TagCache.NonNull().Where(x => x.IsInGroup(a[2]))) {
        var w = new StringWriter(); var o = Console.Out; Console.SetOut(w);
        try { Walk(c, c.Deserialize(s, x), "", 0); } catch (Exception e) { Console.WriteLine("error " + e.Message); }
        Console.SetOut(o);
        foreach (var l in w.ToString().Split('\n')) Console.WriteLine("#" + x.Index + " " + l.TrimEnd('\r')); }
      return 0; }
    var t =c.TagCache.NonNull().First(x => x.IsInGroup(a[2]) && x.Name == a[3]);
    Walk(c, c.Deserialize(s, t), "", 0); return 0; }
  static void Walk(GameCache c, object o, string path, int depth) {
    if (o == null || depth > 6) return;
    foreach (var f in o.GetType().GetFields(BindingFlags.Public | BindingFlags.Instance)) {
      var v = f.GetValue(o); var p = path + "/" + f.Name;
      if (v == null) { Console.WriteLine(p + " = null"); continue; }
      var ty = v.GetType();
      if (v is CachedTag ct) Console.WriteLine(p + " = " + ct.Name + "." + ct.Group);
      else if (ty.IsEnum) Console.WriteLine(p + " = " + v + " (" + Convert.ToInt64(v) + ")");
      else if (v is string || ty.IsPrimitive) Console.WriteLine(p + " = " + v);
      else if (v is byte[] b) Console.WriteLine(p + " = bytes[" + b.Length + "] " + BitConverter.ToString(b.Take(48).ToArray()).Replace("-", ""));
      else if (v is IList l) { Console.WriteLine(p + " count " + l.Count); for (int i = 0; i < Math.Min(l.Count, maxItems); i++) { var e = l[i]; if (e == null) continue; var et = e.GetType(); if (e is string || et.IsPrimitive || et.IsEnum) Console.WriteLine(p + "[" + i + "] = " + e); else Walk(c, e, p + "[" + i + "]", depth + 1); } }
      else if (ty.Name == "StringId") Console.WriteLine(p + " = " + c.StringTable.GetString((TagTool.Common.StringId)v));
      else if (ty.Namespace != null && ty.Namespace.StartsWith("TagTool.Common")) Console.WriteLine(p + " = " + v);
      else Walk(c, v, p, depth + 1);
    } } } }
