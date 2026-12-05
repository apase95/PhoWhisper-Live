import assert from "node:assert/strict";
import {test} from "node:test";
import fixtures from "./live-v1.fixtures.json";
import {valid, validPCM} from "./validate";
for (const f of fixtures) test(f.name, () => assert.equal(f.pcm_bytes === undefined ? valid(f.state, f.sender as "client" | "server", f.message) : validPCM(f.state, f.pcm_bytes), f.valid));
