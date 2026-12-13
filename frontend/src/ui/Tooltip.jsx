import React from "react";
import { Portal } from "@ark-ui/react/portal";
import { Tooltip as ArkTooltip } from "@ark-ui/react/tooltip";

export function Tooltip({ label, placement = "top", children }) {
  return (
    <ArkTooltip.Root
      openDelay={250}
      closeDelay={80}
      positioning={{ placement }}
    >
      <ArkTooltip.Trigger asChild>{children}</ArkTooltip.Trigger>
      <Portal>
        <ArkTooltip.Positioner className="ui-tooltip__positioner">
          <ArkTooltip.Content className="ui-tooltip__content">
            {label}
          </ArkTooltip.Content>
        </ArkTooltip.Positioner>
      </Portal>
    </ArkTooltip.Root>
  );
}
