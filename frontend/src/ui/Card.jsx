import React from "react";

export function Card({ as: Tag = "section", className = "", tone, ...props }) {
  return (
    <Tag className={`ui-card ${className}`} data-tone={tone} {...props} />
  );
}

export function CardHeader({ title, description, actions, className = "" }) {
  return (
    <div className={`ui-card__header ${className}`}>
      <div className="ui-card__heading">
        <h2 className="ui-card__title">{title}</h2>
        {description && (
          <p className="ui-card__description">{description}</p>
        )}
      </div>
      {actions && <div className="ui-card__actions">{actions}</div>}
    </div>
  );
}

export function CardBody({ className = "", ...props }) {
  return <div className={`ui-card__body ${className}`} {...props} />;
}

export function CardFooter({ className = "", ...props }) {
  return <div className={`ui-card__footer ${className}`} {...props} />;
}

export function PageHeader({ title, description, actions, eyebrow }) {
  return (
    <header className="ui-page-header">
      <div className="ui-page-header__text">
        {eyebrow && <p className="ui-page-header__eyebrow">{eyebrow}</p>}
        <h1 className="ui-page-header__title">{title}</h1>
        {description && (
          <p className="ui-page-header__description">{description}</p>
        )}
      </div>
      {actions && <div className="ui-page-header__actions">{actions}</div>}
    </header>
  );
}

export function StatCard({ label, value, hint }) {
  return (
    <Card className="ui-stat" tone="accent">
      <span className="ui-stat__label">{label}</span>
      <strong className="ui-stat__value">{value}</strong>
      {hint && <span className="ui-stat__hint">{hint}</span>}
    </Card>
  );
}
