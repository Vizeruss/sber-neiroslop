import test from "node:test";
import assert from "node:assert/strict";

import {
  isProfileRequestCurrent,
  itemsForProfile,
  profileOf,
  withProfile,
} from "../src/profileState.mjs";

test("profile items are isolated and legacy items use HR director", () => {
  const items = [
    withProfile({ id: "hr" }, "hr_director"),
    withProfile({ id: "repair" }, "repair_manager"),
    { id: "legacy" },
  ];

  assert.deepEqual(
    itemsForProfile(items, "hr_director").map((item) => item.id),
    ["hr", "legacy"],
  );
  assert.deepEqual(
    itemsForProfile(items, "repair_manager").map((item) => item.id),
    ["repair"],
  );
  assert.equal(profileOf({ id: "legacy" }), "hr_director");
});

test("async responses from a previous profile are stale", () => {
  assert.equal(
    isProfileRequestCurrent("repair_manager", "repair_manager"),
    true,
  );
  assert.equal(
    isProfileRequestCurrent("repair_manager", "maintenance_manager"),
    false,
  );
});
