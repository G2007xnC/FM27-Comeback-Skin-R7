using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Text;

namespace Comeback.Scoreboard
{
    // Built from the local FM27 club and localisation tables. Match the full
    // native name before the broadcast plugin truncates it to its short label.
    internal sealed class ClubNames
    {
        private readonly Dictionary<uint,string> clubs=new Dictionary<uint,string>();
        private readonly Dictionary<string,uint> aliases=new Dictionary<string,uint>(StringComparer.Ordinal);
        internal int Count => clubs.Count;
        internal int AliasCount => aliases.Count;
        internal ClubNames(Stream input)
        {
            using(var gz=new GZipStream(input,CompressionMode.Decompress))
            using(var reader=new StreamReader(gz,Encoding.UTF8))
            {
                string line;
                bool readingAliases=false;
                while((line=reader.ReadLine())!=null)
                {
                    if(line.Length==0){ readingAliases=true;continue; }
                    int i=line.IndexOf('\t');
                    uint uid;
                    if(i<=0 || !uint.TryParse(line.Substring(0,i),out uid) || i==line.Length-1)
                        throw new InvalidDataException("Malformed English name index");
                    var name=line.Substring(i+1);
                    if(!readingAliases)clubs.Add(uid,name);
                    else if(clubs.ContainsKey(uid))aliases.Add(name,uid);
                }
            }
            if(Count==0 || AliasCount==0)throw new InvalidDataException("Missing name index");
        }
        private static string Compact(string value)
        {
            var s=new StringBuilder(value.Length);
            foreach(char c in value)
                if(!char.IsWhiteSpace(c) && c!='\u200b' && c!='\ufeff')s.Append(c);
            return s.ToString();
        }
        internal string English(uint uid,string native)
        {
            // FM supplies the same database UID regardless of UI language.
            string original;
            if(uid!=0 && clubs.TryGetValue(uid,out original))return original;
            bool empty=string.IsNullOrWhiteSpace(native);
            if(!empty)
            {
                bool chinese=false;
                foreach(char c in native)
                    if((c>='\u3400' && c<='\u9fff') || (c>='\uf900' && c<='\ufaff')){chinese=true;break;}
                if(!chinese)return native;
            }
            uint other;
            if(!empty && aliases.TryGetValue(Compact(native),out other) && clubs.TryGetValue(other,out original))
                return original;
            return native;
        }
        // Only the F9 view gets a bilingual projection. Keep the underlying
        // roster, its IDs and the plugin's original order completely intact.
        internal List<KeyValuePair<uint,string>> RosterRows(List<KeyValuePair<uint,string>> rows)
        {
            if(rows==null)return null;
            var view=new List<KeyValuePair<uint,string>>(rows.Count);
            foreach(var entry in rows)
            {
                string local=entry.Value??string.Empty;
                string en=English(entry.Key,local);
                string text=local;
                if(string.IsNullOrWhiteSpace(local))text=en;
                else if(!string.IsNullOrEmpty(en) && !string.Equals(local.Trim(),en.Trim(),StringComparison.OrdinalIgnoreCase) && local.IndexOf('\n')<0)
                    text=local+"\n"+en;
                view.Add(new KeyValuePair<uint,string>(entry.Key,text));
            }
            return view;
        }

        // The two live teams use CurrentTeamName. The other F9 rows pass their
        // view text back to ResolveUserShortName. Neither path may send a
        // caption or newline to the plugin's default abbreviation function.
        private static bool IsUpper(char c) => c>='A' && c<='Z';
        internal string ScoreName(uint uid,string text)
        {
            int split=text==null?-1:text.IndexOf('\n');
            if(split>0)text=text.Substring(0,split);
            // An explicit code is already ready for the scoreboard. Keep it
            // even when the F9 club caption carries a longer database name.
            if(text!=null && text.Length==3 && IsUpper(text[0]) && IsUpper(text[1]) && IsUpper(text[2]))return text;
            return English(uid,text);
        }
    }
}