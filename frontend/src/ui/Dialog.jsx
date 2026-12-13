import React from "react";
import { Dialog } from "@ark-ui/react/dialog";
import { Portal } from "@ark-ui/react/portal";
import { Button } from "./Button.jsx";
import { CloseIcon } from "./Icons.jsx";

export function ConfirmDialog({
  open,
  onOpenChange,
  title,
  description,
  confirmLabel = "Удалить",
  cancelLabel = "Отмена",
  danger = true,
  onConfirm,
}) {
  return (
    <Dialog.Root
      role="alertdialog"
      open={open}
      onOpenChange={(details) => onOpenChange(details.open)}
      lazyMount
      unmountOnExit
    >
      <Portal>
        <Dialog.Backdrop className="ui-dialog__backdrop" />
        <Dialog.Positioner className="ui-dialog__positioner">
          <Dialog.Content className="ui-dialog__content">
            <Dialog.Title className="ui-dialog__title">{title}</Dialog.Title>
            {description && (
              <Dialog.Description className="ui-dialog__description">
                {description}
              </Dialog.Description>
            )}
            <div className="ui-dialog__actions">
              <Dialog.CloseTrigger asChild>
                <Button variant="secondary">{cancelLabel}</Button>
              </Dialog.CloseTrigger>
              <Dialog.CloseTrigger asChild>
                <Button
                  variant={danger ? "danger" : "primary"}
                  onClick={onConfirm}
                >
                  {confirmLabel}
                </Button>
              </Dialog.CloseTrigger>
            </div>
            <Dialog.CloseTrigger asChild>
              <button className="ui-dialog__close" aria-label="Закрыть">
                <CloseIcon size={16} />
              </button>
            </Dialog.CloseTrigger>
          </Dialog.Content>
        </Dialog.Positioner>
      </Portal>
    </Dialog.Root>
  );
}
