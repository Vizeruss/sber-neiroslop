import React, { forwardRef } from "react";
import { Field } from "@ark-ui/react/field";

export const TextField = forwardRef(function TextField(
  {
    label,
    hint,
    error,
    hideLabel = false,
    className = "",
    ...props
  },
  ref,
) {
  return (
    <Field.Root className={`ui-field ${className}`} invalid={Boolean(error)}>
      <Field.Label className={hideLabel ? "sr-only" : "ui-field__label"}>
        {label}
      </Field.Label>
      <Field.Input ref={ref} className="ui-field__input" {...props} />
      {hint && <Field.HelperText className="ui-field__hint">{hint}</Field.HelperText>}
      {error && <Field.ErrorText className="ui-field__error">{error}</Field.ErrorText>}
    </Field.Root>
  );
});

export const TextareaField = forwardRef(function TextareaField(
  {
    label,
    hint,
    error,
    hideLabel = false,
    className = "",
    ...props
  },
  ref,
) {
  return (
    <Field.Root className={`ui-field ${className}`} invalid={Boolean(error)}>
      <Field.Label className={hideLabel ? "sr-only" : "ui-field__label"}>
        {label}
      </Field.Label>
      <Field.Textarea ref={ref} className="ui-field__textarea" {...props} />
      {hint && <Field.HelperText className="ui-field__hint">{hint}</Field.HelperText>}
      {error && <Field.ErrorText className="ui-field__error">{error}</Field.ErrorText>}
    </Field.Root>
  );
});
