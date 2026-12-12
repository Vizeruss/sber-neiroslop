import { useEffect, useState } from "react";

import { api } from "./api.js";

const EMPTY = { sites: [], departments: [], grades: [], years: [] };

export function useMeta() {
  const [meta, setMeta] = useState(EMPTY);

  useEffect(() => {
    let active = true;
    api("/meta")
      .then((value) => {
        if (active) setMeta(value);
      })
      .catch(() => {
        if (active) setMeta(EMPTY);
      });
    return () => {
      active = false;
    };
  }, []);

  return meta;
}
