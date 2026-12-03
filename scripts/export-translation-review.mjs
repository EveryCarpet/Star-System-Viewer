import {createHash} from "node:crypto";
import {mkdir, writeFile} from "node:fs/promises";
import {resolve} from "node:path";
import {fileURLToPath} from "node:url";
import {messages} from "../public/assets/js/ui-messages.mjs";
import {proseMessages} from "../public/assets/js/ui-prose-messages.mjs";
import {LANGUAGES} from "../public/assets/js/i18n.mjs";

export function createReviewPacket(locale) {
  const index=LANGUAGES.findIndex(language=>language.id===locale);
  if(index < 1) throw new Error("Choose ar, zh, fr, ru, es, or --all.");
  const entries=Object.keys(messages).sort().map(source=>{
    const translation=messages[source][index-1];
    return {
      source, translation,
      content_group:Object.hasOwn(proseMessages,source) ? "prose_or_diagnostic" : "interface",
      baseline_sha256:createHash("sha256").update(source+"\0"+translation).digest("hex"),
      review_status:"pending", suggested_translation:"", reviewer_notes:"",
    };
  });
  return {
    schema:"ssv-translation-review/v1", locale,
    language:LANGUAGES[index].name,
    translation_origin:"AI-authored; no human/native-speaker sign-off recorded",
    review_status:"pending_human_review", reviewer:null, reviewed_at_utc:null,
    dictionary_sha256:createHash("sha256").update(JSON.stringify(entries)).digest("hex"),
    instructions:[
      "Review in context in /viewer, /catalog and /about, including a narrow screen.",
      "Do not change source, baseline_sha256, identifiers, units or {named_parameters}.",
      "Put proposed corrections in suggested_translation and reasoning in reviewer_notes.",
      "Use approved or changes_requested per entry only after actual human review.",
      "Check scientific meaning: barycenter is not body center; estimate is not measurement.",
      "Review Arabic direction and complete ISO timestamps; Chinese uses Simplified characters.",
      "This packet is not auto-imported and cannot certify its own review. Return it for a diff and tests.",
    ],
    entries,
  };
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const requested=process.argv[2] || "--all";
  const locales=requested === "--all" ? LANGUAGES.slice(1).map(language=>language.id) : [requested];
  const packets=locales.map(createReviewPacket);
  // Generated review copies are deliberately excluded by the existing node_modules rule.
  const directory=new URL("../frontend/node_modules/.cache/translation-review/",import.meta.url);
  await mkdir(directory,{recursive:true});
  for(const packet of packets) {
    const destination=new URL(packet.locale+"-"+packet.dictionary_sha256.slice(0,12)+".json",directory);
    try {
      await writeFile(destination,JSON.stringify(packet,null,2)+"\n",{encoding:"utf8",flag:"wx"});
    } catch(error) {
      if(error.code !== "EEXIST") throw error;
      // Never overwrite a reviewer's edits when exporting the same baseline again.
    }
    console.log(fileURLToPath(destination));
  }
}
