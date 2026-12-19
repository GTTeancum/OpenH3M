// Official H3EK ManagedBlam automation for the asset library. No tag serializer.
// Build: csc /platform:x64 /highentropyva- (ManagedBlam asserts on >4 GB addresses).
// Always launch through hidden_run.py (private desktop).
// Usage: TagEdit.exe <kit> <plan.json>
// Plan: {"ops":[{...}]} with op one of:
//   dump  {tag, out}                 recursive field dump (path<TAB>type<TAB>value) to file
//   copy  {from, to}                 file copy of an existing tag to a new allowed path (fails if exists unless overwrite)
//   new   {tag}                      create empty tag of the extension's group
//   set   {tag, field, value}        set a field by ManagedBlam path (Struct:/Block:[i]/name)
//   add   {tag, block, count}        append elements to a block
//   clear {tag, block}               remove all elements from a block
//   remove {tag, block, index}
//   duplicate {tag, block, index}   append a copy of an element (ManagedBlam DuplicateElement)
// Writes are confined to the allowed roots below.
using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Collections.Generic;
using System.Web.Script.Serialization;
using Bungie;
using Bungie.Tags;

class TagEdit
{
    static readonly string[] Allowed = {
        @"objects\weapons\pistol\ce_magnum\",
        @"objects\weapons\rifle\reach_dmr\",
        @"objects\vehicles\reach_falcon\",
        @"objects\vehicles\reach_revenant\",
        @"levels\test\asset_library_test\",
        @"ui\chud\reach_dmr",   // DMR HUD: stock Battle Rifle HUD with a DMR icon (user 2026-11-30)
        @"ui\chud\ce_magnum",   // CE Magnum HUD: stock Magnum HUD plus the stock Battle Rifle scope (user 2026-11-30)
        @"objects\scenery\destiny_poster\",   // ODST Destiny Awaits poster from the user's ODST disc (user 2026-12-01)
        @"objects\multi\bracketless_teleporter\",   // teleporters without brackets in a match (user 2026-12-17)
        @"levels\test\bracketless_test\",   // throwaway test copy of Sandbox for the bracketless teleporters
        @"levels\test\beavercreek\",   // Beaver Creek: two-way teleporters without the head bracket (user 2026-12-19)
    };
    static string Kit;
    static void Check(string rel)
    {
        var r = rel.ToLowerInvariant();
        if (r.Contains("..") || !Allowed.Any(a => r.StartsWith(a)))
            throw new InvalidOperationException("Write outside asset-library roots refused: " + rel);
    }
    static TagPath TP(string rel)
    {
        var ext = Path.GetExtension(rel).TrimStart('.');
        return TagPath.FromPathAndExtension(rel.Substring(0, rel.Length - ext.Length - 1), ext);
    }
    static string Value(TagField f)
    {
        try
        {
            if (f is TagFieldReference) { var p = ((TagFieldReference)f).Path; return p == null ? "" : p.RelativePathWithExtension; }
            if (f is TagFieldEnum) { var e = (TagFieldEnum)f; return e.Value + ":" + (e.Value >= 0 && e.Value < e.Items.Length ? e.Items[e.Value].EnumName : ""); }
            if (f is TagFieldFlags) { var fl = (TagFieldFlags)f; return string.Join("|", fl.Items.Where(i => fl.TestBit(i.FlagName)).Select(i => i.FlagName)); }
            if (f is TagFieldBlockIndex) return ((TagFieldBlockIndex)f).Value.ToString();
            if (f is TagFieldElementArray) return string.Join(",", ((TagFieldElementArray)f).GetStringData());
            if (f is TagFieldElement) return ((TagFieldElement)f).GetStringData();
        }
        catch (Exception ex) { return "<" + ex.GetType().Name + ">"; }
        return "";
    }
    static void Dump(IEnumerable<TagField> fields, string prefix, StringBuilder sb)
    {
        foreach (var f in fields)
        {
            if (f is TagFieldExplanation || f is TagFieldCustom) continue;
            var name = f.FieldName;
            if (f is TagFieldBlock)
            {
                var b = (TagFieldBlock)f;
                sb.AppendLine(prefix + "Block:" + name + "\tblock\t" + b.Elements.Count);
                for (int i = 0; i < b.Elements.Count; i++) Dump(b.Elements[i].Fields, prefix + "Block:" + name + "[" + i + "]/", sb);
            }
            else if (f is TagFieldStruct)
            {
                var s = (TagFieldStruct)f;
                for (int i = 0; i < s.Elements.Count; i++) Dump(s.Elements[i].Fields, prefix + "Struct:" + name + "[" + i + "]/", sb);
            }
            else if (f is TagFieldArray)
            {
                var a = (TagFieldArray)f;
                for (int i = 0; i < a.Elements.Count; i++) Dump(a.Elements[i].Fields, prefix + "Array:" + name + "[" + i + "]/", sb);
            }
            else sb.AppendLine(prefix + name + "\t" + f.GetType().Name.Replace("TagField", "") + "\t" + Value(f));
        }
    }
    static void Set(TagField f, string v)
    {
        if (f is TagFieldReference)
        {
            ((TagFieldReference)f).Path = string.IsNullOrEmpty(v) ? null : TP(v);
        }
        else if (f is TagFieldEnum)
        {
            var e = (TagFieldEnum)f; int n;
            if (int.TryParse(v, out n)) e.Value = n;
            else { var it = e.Items.FirstOrDefault(i => i.EnumName == v); if (it == null) throw new ArgumentException("enum " + v); e.Value = it.EnumIndex; }
        }
        else if (f is TagFieldFlags)
        {
            var fl = (TagFieldFlags)f; var want = new HashSet<string>(v.Split(new[] { '|' }, StringSplitOptions.RemoveEmptyEntries));
            foreach (var w in want) if (!fl.Items.Any(i => i.FlagName == w)) throw new ArgumentException("flag " + w);
            foreach (var i in fl.Items) fl.SetBit(i.FlagName, want.Contains(i.FlagName));
        }
        else if (f is TagFieldBlockIndex) ((TagFieldBlockIndex)f).Value = int.Parse(v);
        else if (f is TagFieldElementArray) { if (!((TagFieldElementArray)f).SetStringData(v.Split(','))) throw new ArgumentException("array rejected " + v); }
        else if (f is TagFieldElement) { if (!((TagFieldElement)f).SetStringData(v)) throw new ArgumentException("SetStringData rejected " + v); }
        else throw new ArgumentException("unsupported field type " + f.GetType().Name);
    }
    static void CopyFields(IEnumerable<TagField> from, IEnumerable<TagField> to)
    {
        var a = from.ToList(); var b = to.ToList();
        if (a.Count != b.Count) throw new InvalidOperationException("field layouts differ");
        for (int i = 0; i < a.Count; i++)
        {
            TagField x = a[i], y = b[i];
            if (x is TagFieldExplanation || x is TagFieldCustom) continue;
            if (x is TagFieldBlock)
            {
                var xb = (TagFieldBlock)x; var yb = (TagFieldBlock)y;
                while (yb.Elements.Count > 0) yb.RemoveElement(0);
                for (int k = 0; k < xb.Elements.Count; k++) { yb.AddElement(); CopyFields(xb.Elements[k].Fields, yb.Elements[k].Fields); }
            }
            else if (x is TagFieldStruct)
            {
                var xs = (TagFieldStruct)x; var ys = (TagFieldStruct)y;
                for (int k = 0; k < xs.Elements.Count && k < ys.Elements.Count; k++) CopyFields(xs.Elements[k].Fields, ys.Elements[k].Fields);
            }
            else if (x is TagFieldArray)
            {
                var xa = (TagFieldArray)x; var ya = (TagFieldArray)y;
                for (int k = 0; k < xa.Elements.Count && k < ya.Elements.Count; k++) CopyFields(xa.Elements[k].Fields, ya.Elements[k].Fields);
            }
            else if (x is TagFieldData) ((TagFieldData)y).SetData(((TagFieldData)x).GetData());
            else if (x is TagFieldReference) ((TagFieldReference)y).Path = ((TagFieldReference)x).Path;
            else if (x is TagFieldEnum) ((TagFieldEnum)y).Value = ((TagFieldEnum)x).Value;
            else if (x is TagFieldFlags) { var xf = (TagFieldFlags)x; var yf = (TagFieldFlags)y; foreach (var it in xf.Items) yf.SetBit(it.FlagName, xf.TestBit(it.FlagName)); }
            else if (x is TagFieldBlockIndex) ((TagFieldBlockIndex)y).Value = ((TagFieldBlockIndex)x).Value;
            else if (x is TagFieldElementArray) ((TagFieldElementArray)y).SetStringData(((TagFieldElementArray)x).GetStringData());
            else if (x is TagFieldElement) ((TagFieldElement)y).SetStringData(((TagFieldElement)x).GetStringData());
        }
    }
    // SelectField returns the first field with a name; explanations can share names with real fields.
    static TagField Resolve(TagFile t, string path)
    {
        var f = t.SelectField(path);
        if (!(f is TagFieldExplanation) && !(f is TagFieldCustom)) return f;
        string name = f.FieldName;
        IEnumerable<TagField> siblings = f.GetParentElement().Fields;
        foreach (var c in siblings)
            if (c.FieldName == name && !(c is TagFieldExplanation) && !(c is TagFieldCustom)) return c;
        throw new ArgumentException("no value field named " + name);
    }
    static int Main(string[] args)
    {
        Kit = Path.GetFullPath(args[0]);
        var plan = new JavaScriptSerializer().Deserialize<Dictionary<string, object>>(File.ReadAllText(args[1]));
        Directory.SetCurrentDirectory(Kit);
        ManagedBlamSystem.InitializeProject(InitializationType.TagsOnly, Kit);
        var tags = Path.Combine(Kit, "tags");
        var open = new Dictionary<string, TagFile>(StringComparer.OrdinalIgnoreCase);
        Func<string, TagFile> get = rel =>
        {
            TagFile t;
            if (!open.TryGetValue(rel, out t)) { t = new TagFile(TP(rel)); open[rel] = t; }
            return t;
        };
        int n = 0;
        foreach (Dictionary<string, object> op in (System.Collections.ArrayList)plan["ops"])
        {
            var kind = (string)op["op"];
            Func<string, string> S = k => op.ContainsKey(k) ? Convert.ToString(op[k], System.Globalization.CultureInfo.InvariantCulture) : null;
            try
            {
                switch (kind)
                {
                    case "dump":
                        {
                            var sb = new StringBuilder(); Dump(get(S("tag")).Fields, "", sb);
                            File.WriteAllText(S("out"), sb.ToString()); break;
                        }
                    case "copy":
                        {
                            Check(S("to"));
                            var dst = Path.Combine(tags, S("to"));
                            if (File.Exists(dst) && S("overwrite") != "True") throw new IOException("exists: " + S("to"));
                            Directory.CreateDirectory(Path.GetDirectoryName(dst));
                            File.Copy(Path.Combine(tags, S("from")), dst, true); break;
                        }
                    case "new":
                        {
                            Check(S("tag"));
                            if (File.Exists(Path.Combine(tags, S("tag")))) throw new IOException("exists: " + S("tag"));
                            var t = new TagFile(); t.New(TP(S("tag"))); open[S("tag")] = t; break;
                        }
                    case "set":
                        Check(S("tag")); Set(Resolve(get(S("tag")), S("field")), S("value")); break;
                    case "add":
                        {
                            Check(S("tag")); var b = (TagFieldBlock)get(S("tag")).SelectField(S("block"));
                            int c = op.ContainsKey("count") ? Convert.ToInt32(op["count"]) : 1;
                            for (int i = 0; i < c; i++) b.AddElement(); break;
                        }
                    case "listflags":
                        {
                            var fl = (TagFieldFlags)Resolve(get(S("tag")), S("field"));
                            File.WriteAllText(S("out"), string.Join(Environment.NewLine, fl.Items.Select(i => i.FlagIndex + " " + i.FlagName + " " + (fl.TestBit(i.FlagName) ? "SET" : "")))); break;
                        }
                    case "duplicate":
                        Check(S("tag")); ((TagFieldBlock)get(S("tag")).SelectField(S("block"))).DuplicateElement(Convert.ToInt32(op["index"])); break;
                    case "clear":
                        Check(S("tag")); ((TagFieldBlock)get(S("tag")).SelectField(S("block"))).RemoveAllElements(); break;
                    case "paste":
                        {
                            // copy element [index] of a block in tag "from" and append it to the same-named block in
                            // "tag", field by field (blocks, structs and arrays recursively; data fields byte for byte)
                            Check(S("tag"));
                            var src = (TagFieldBlock)get(S("from")).SelectField(S("block"));
                            var dst = (TagFieldBlock)get(S("tag")).SelectField(S("to_block") ?? S("block"));
                            dst.AddElement();
                            CopyFields(src.Elements[Convert.ToInt32(op["index"])].Fields, dst.Elements[dst.Elements.Count - 1].Fields);
                            break;
                        }
                    case "remove":
                        Check(S("tag")); ((TagFieldBlock)get(S("tag")).SelectField(S("block"))).RemoveElement(Convert.ToInt32(op["index"])); break;
                    default: throw new ArgumentException("op " + kind);
                }
            }
            catch (Exception ex)
            {
                Console.WriteLine("OP_FAILED " + n + " " + kind + " " + S("tag") + " " + S("field") + " : " + ex.Message);
                foreach (var t in open.Values) t.Dispose();
                return 2;
            }
            n++;
        }
        foreach (var kv in open)
        {
            if (Allowed.Any(a => kv.Key.ToLowerInvariant().StartsWith(a))) kv.Value.Save();
            kv.Value.Dispose();
        }
        Console.WriteLine("TAGEDIT_OK " + n + " ops");
        return 0;
    }
}
