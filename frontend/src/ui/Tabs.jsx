import React from "react";
import { Tabs } from "@ark-ui/react/tabs";

export function SegmentedTabs({
  value,
  onValueChange,
  options,
  content,
  label,
  className = "",
}) {
  return (
    <Tabs.Root
      className={`ui-tabs ${className}`}
      value={value}
      onValueChange={(details) => {
        if (details.value) onValueChange(details.value);
      }}
    >
      <Tabs.List className="ui-tabs__list" aria-label={label}>
        {options.map((option) => (
          <Tabs.Trigger
            className="ui-tabs__trigger"
            key={option.value}
            value={option.value}
          >
            {option.icon && (
              <span className="ui-tabs__icon">{option.icon}</span>
            )}
            {option.label}
          </Tabs.Trigger>
        ))}
      </Tabs.List>
      {options.map((option) => (
        <Tabs.Content
          className="ui-tabs__content"
          key={option.value}
          value={option.value}
        >
          {content[option.value]}
        </Tabs.Content>
      ))}
    </Tabs.Root>
  );
}
