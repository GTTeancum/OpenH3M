// Tag references of a tag in a Halo 3 PC cache (MCC / H3EK build-cache-file output). Halo Online packages list each tag's
// dependencies; Gen3 caches do not, so the walk reads them from the deserialized tag (every CachedTag it holds, at any
// depth). Installation 08 (2026-12-04): the Halo campaign's warthog-run sky from the H3EK-built donor level.
using System;
using System.Collections;
using System.Collections.Generic;
using System.Reflection;
using TagTool.Cache;
namespace Ho2H3
{
    static class Gen3Refs
    {
        static readonly Dictionary<Type, FieldInfo[]> Fields = new Dictionary<Type, FieldInfo[]>();
        static Stream0 Open(GameCache c) { if (_c != c) { _s?.Dispose(); _s = new Stream0(Program.OpenStream(c)); _c = c; } return _s; }
        static GameCache _c; static Stream0 _s;
        sealed class Stream0 : IDisposable { public readonly System.IO.Stream S; public Stream0(System.IO.Stream s) { S = s; } public void Dispose() => S.Dispose(); }
        public static List<int> Of(GameCache cache, CachedTag tag)
        {
            var found = new List<int>(); var seen = new HashSet<int>();
            object def;
            try { def = cache.Deserialize(Open(cache).S, tag); } catch { return found; }
            Walk(def, found, seen, 0);
            return found;
        }
        static void Walk(object o, List<int> found, HashSet<int> seen, int depth)
        {
            if (o == null || depth > 64) return;
            if (o is CachedTag ct) { if (ct.Index >= 0 && seen.Add(ct.Index)) found.Add(ct.Index); return; }
            var t = o.GetType();
            if (t.IsPrimitive || t.IsEnum || o is string || o is byte[]) return;
            if (o is IList list)
            {
                var et = t.IsArray ? t.GetElementType() : (t.IsGenericType ? t.GetGenericArguments()[0] : null);
                if (et != null && (et.IsPrimitive || et.IsEnum)) return;
                foreach (var e in list) Walk(e, found, seen, depth + 1);
                return;
            }
            if (t.Namespace == null || !t.Namespace.StartsWith("TagTool")) return;
            if (!Fields.TryGetValue(t, out var fs)) Fields[t] = fs = t.GetFields(BindingFlags.Instance | BindingFlags.Public);
            foreach (var f in fs)
            {
                var ft = f.FieldType;
                if (ft.IsPrimitive || ft.IsEnum || ft == typeof(string) || ft == typeof(byte[])) continue;
                Walk(f.GetValue(o), found, seen, depth + 1);
            }
        }
    }
}
