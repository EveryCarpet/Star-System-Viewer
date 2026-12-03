import test from "node:test";
import assert from "node:assert/strict";
import {readdirSync, readFileSync} from "node:fs";
import ts from "../frontend/node_modules/typescript/lib/typescript.js";
import {messages} from "../public/assets/js/ui-messages.mjs";

// Uses the already-installed compiler, not a second parser dependency.
test("literal React translation keys have all five translations", () => {
  const missing = [];
  let checked = 0;
  function walk(directory) {
    for (const entry of readdirSync(directory, {withFileTypes:true})) {
      const path = new URL(entry.name + (entry.isDirectory() ? "/" : ""), directory);
      if (entry.isDirectory()) { walk(path); continue; }
      if (!/\.tsx?$/.test(entry.name)) continue;
      const source = ts.createSourceFile(path.pathname, readFileSync(path,"utf8"), ts.ScriptTarget.Latest, true);
      function check(argument) {
        if (!argument) return;
        if (ts.isStringLiteral(argument)) {
          checked++;
          if (!Object.hasOwn(messages, argument.text)) missing.push(argument.text);
        } else if (ts.isConditionalExpression(argument)) {
          check(argument.whenTrue); check(argument.whenFalse);
        } else if (ts.isBinaryExpression(argument) && argument.operatorToken.kind === ts.SyntaxKind.QuestionQuestionToken) {
          check(argument.right);
        }
      }
      function visit(node) {
        if (ts.isCallExpression(node) && node.expression.getText(source) === "t") check(node.arguments[0]);
        ts.forEachChild(node, visit);
      }
      visit(source);
    }
  }
  walk(new URL("../frontend/src/",import.meta.url));
  assert.ok(checked > 100, "Scan must actually cover the rendered interface");
  assert.deepEqual(missing, [], "Add authored translations rather than silently falling back for known UI keys");
});
