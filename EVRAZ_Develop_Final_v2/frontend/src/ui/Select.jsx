import React, { useMemo } from "react";
import { Portal } from "@ark-ui/react/portal";
import { Select, createListCollection } from "@ark-ui/react/select";
import { CheckIcon, ChevronDownIcon } from "./Icons.jsx";

export function SelectField({
  label,
  value,
  onValueChange,
  items,
  placeholder = "Выберите значение",
  hideLabel = false,
  disabled = false,
  name,
  className = "",
}) {
  const collection = useMemo(
    () =>
      createListCollection({
        items: items.map((item) => ({
          label: String(item.label),
          value: String(item.value),
        })),
      }),
    [items],
  );

  return (
    <Select.Root
      className={`ui-select ${className}`}
      collection={collection}
      value={value ? [value] : []}
      onValueChange={(details) => onValueChange(details.value[0] ?? "")}
      positioning={{ sameWidth: true, fitViewport: true, placement: "bottom-start" }}
      disabled={disabled}
      name={name}
    >
      <Select.Label className={hideLabel ? "sr-only" : "ui-select__label"}>
        {label}
      </Select.Label>
      <Select.Control className="ui-select__control">
        <Select.Trigger className="ui-select__trigger">
          <Select.ValueText
            className="ui-select__value"
            placeholder={placeholder}
          />
          <Select.Indicator className="ui-select__indicator">
            <ChevronDownIcon size={16} />
          </Select.Indicator>
        </Select.Trigger>
      </Select.Control>
      <Portal>
        <Select.Positioner className="ui-select__positioner">
          <Select.Content className="ui-select__content">
            <Select.ItemGroup className="ui-select__group">
              {collection.items.map((item) => (
                <Select.Item
                  className="ui-select__item"
                  key={item.value}
                  item={item}
                >
                  <Select.ItemText>{item.label}</Select.ItemText>
                  <Select.ItemIndicator className="ui-select__check">
                    <CheckIcon size={14} />
                  </Select.ItemIndicator>
                </Select.Item>
              ))}
            </Select.ItemGroup>
          </Select.Content>
        </Select.Positioner>
      </Portal>
      <Select.HiddenSelect />
    </Select.Root>
  );
}
