import React, { forwardRef } from "react";

export const Button = forwardRef(function Button(
  {
    variant = "secondary",
    size = "md",
    icon = null,
    className = "",
    children,
    type = "button",
    ...props
  },
  ref,
) {
  return (
    <button
      ref={ref}
      type={type}
      className={`ui-button ${className}`}
      data-variant={variant}
      data-size={size}
      {...props}
    >
      {icon && <span className="ui-button__icon">{icon}</span>}
      {children}
    </button>
  );
});

export const IconButton = forwardRef(function IconButton(
  {
    label,
    variant = "ghost",
    size = "md",
    className = "",
    children,
    type = "button",
    ...props
  },
  ref,
) {
  return (
    <button
      ref={ref}
      type={type}
      className={`ui-icon-button ${className}`}
      data-variant={variant}
      data-size={size}
      aria-label={label}
      title={label}
      {...props}
    >
      {children}
    </button>
  );
});
