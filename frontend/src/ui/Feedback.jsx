import React from "react";
import { AlertIcon, InfoIcon } from "./Icons.jsx";

export function Badge({ tone = "neutral", className = "", ...props }) {
  return (
    <span
      className={`ui-badge ${className}`}
      data-tone={tone}
      {...props}
    />
  );
}

export function Spinner({ label = "Загрузка" }) {
  return (
    <span className="ui-spinner" role="status" aria-label={label}>
      <i />
      <i />
      <i />
    </span>
  );
}

export function EmptyState({ icon, title, description, action }) {
  return (
    <div className="ui-empty">
      {icon && <div className="ui-empty__icon">{icon}</div>}
      <h2 className="ui-empty__title">{title}</h2>
      {description && <p className="ui-empty__description">{description}</p>}
      {action && <div className="ui-empty__action">{action}</div>}
    </div>
  );
}

export function Alert({ tone = "error", title, children, action }) {
  const Icon = tone === "info" ? InfoIcon : AlertIcon;
  return (
    <div className="ui-alert" data-tone={tone} role="status">
      <span className="ui-alert__icon">
        <Icon size={18} />
      </span>
      <div className="ui-alert__body">
        {title && <p className="ui-alert__title">{title}</p>}
        {children && <p className="ui-alert__text">{children}</p>}
      </div>
      {action && <div className="ui-alert__action">{action}</div>}
    </div>
  );
}
