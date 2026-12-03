import test from "node:test";
import assert from "node:assert/strict";
import {createReviewPacket} from "./export-translation-review.mjs";
import {messages} from "../public/assets/js/ui-messages.mjs";

test("each language gets a deterministic review packet, not fabricated human approval",()=>{
  for(const locale of ["ar","zh","fr","ru","es"]) {
    const packet=createReviewPacket(locale);
    assert.equal(packet.entries.length,Object.keys(messages).length);
    assert.equal(packet.review_status,"pending_human_review");
    assert.equal(packet.reviewer,null);
    assert.equal(packet.reviewed_at_utc,null);
    assert.ok(packet.entries.every(entry=>entry.review_status==="pending"));
    assert.deepEqual(packet,createReviewPacket(locale));
    assert.match(packet.dictionary_sha256,/^[0-9a-f]{64}$/);
    assert.ok(packet.entries.every(entry=>entry.baseline_sha256.length===64));
  }
});
test("review export accepts only supported non-English languages",()=>{
  for(const locale of ["en","de","../../private",null]) {
    assert.throws(()=>createReviewPacket(locale),/Choose/);
  }
});
