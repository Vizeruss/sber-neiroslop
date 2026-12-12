import React from "react";
import { Portal } from "@ark-ui/react/portal";
import { Toast, Toaster, createToaster } from "@ark-ui/react/toast";
import { CloseIcon } from "./Icons.jsx";

export const toast = createToaster({
  placement: "bottom-end",
  gap: 10,
  max: 4,
  duration: 4200,
});

export function ToastProvider({ children }) {
  return (
    <>
      {children}
      <Portal>
        <Toaster toaster={toast}>
          {(item) => (
            <Toast.Root key={item.id} className="ui-toast" data-type={item.type}>
              <div className="ui-toast__body">
                <Toast.Title className="ui-toast__title">
                  {item.title}
                </Toast.Title>
                {item.description && (
                  <Toast.Description className="ui-toast__description">
                    {item.description}
                  </Toast.Description>
                )}
              </div>
              <Toast.CloseTrigger
                className="ui-toast__close"
                aria-label="Закрыть уведомление"
              >
                <CloseIcon size={14} />
              </Toast.CloseTrigger>
            </Toast.Root>
          )}
        </Toaster>
      </Portal>
    </>
  );
}
