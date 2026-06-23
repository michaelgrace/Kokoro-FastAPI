"use client"

import * as React from "react"

import type {
  ToastActionElement,
  ToastProps,
} from "@/components/ui/toast"

const TOAST_LIMIT = 1
const TOAST_REMOVE_DELAY = 1000000

type ToasterToast = ToastProps & {
  id: string
  title?: React.ReactNode
  description?: React.ReactNode
  action?: ToastActionElement
}

type ToastStore = {
  count: number
  state: State
  listeners: Array<(state: State) => void>
  timeouts: Map<string, ReturnType<typeof setTimeout>>
}

function getToastStore(): ToastStore {
  const globalWithStore = globalThis as unknown as {
    __creatorstudio_toast_store__?: ToastStore
  }

  if (!globalWithStore.__creatorstudio_toast_store__) {
    globalWithStore.__creatorstudio_toast_store__ = {
      count: 0,
      state: { toasts: [] },
      listeners: [],
      timeouts: new Map(),
    }
  }

  return globalWithStore.__creatorstudio_toast_store__
}

function genId() {
  const store = getToastStore()
  store.count = (store.count + 1) % Number.MAX_SAFE_INTEGER
  return store.count.toString()
}

type Action =
  | {
      type: "ADD_TOAST"
      toast: ToasterToast
    }
  | {
      type: "UPDATE_TOAST"
      toast: Partial<ToasterToast>
    }
  | {
      type: "DISMISS_TOAST"
      toastId?: ToasterToast["id"]
    }
  | {
      type: "REMOVE_TOAST"
      toastId?: ToasterToast["id"]
    }

interface State {
  toasts: ToasterToast[]
}

const addToRemoveQueue = (toastId: string) => {
  const store = getToastStore()

  if (store.timeouts.has(toastId)) {
    return
  }

  const timeout = setTimeout(() => {
    store.timeouts.delete(toastId)
    dispatch({
      type: "REMOVE_TOAST",
      toastId: toastId,
    })
  }, TOAST_REMOVE_DELAY)

  store.timeouts.set(toastId, timeout)
}

export const reducer = (state: State, action: Action): State => {
  switch (action.type) {
    case "ADD_TOAST":
      return {
        ...state,
        toasts: [action.toast, ...state.toasts].slice(0, TOAST_LIMIT),
      }

    case "UPDATE_TOAST":
      return {
        ...state,
        toasts: state.toasts.map((t) =>
          t.id === action.toast.id ? { ...t, ...action.toast } : t
        ),
      }

    case "DISMISS_TOAST": {
      const { toastId } = action

      if (toastId) {
        addToRemoveQueue(toastId)
      } else {
        state.toasts.forEach((toast) => {
          addToRemoveQueue(toast.id)
        })
      }

      return {
        ...state,
        toasts: state.toasts.map((t) =>
          t.id === toastId || toastId === undefined
            ? {
                ...t,
                open: false,
              }
            : t
        ),
      }
    }
    case "REMOVE_TOAST":
      if (action.toastId === undefined) {
        return {
          ...state,
          toasts: [],
        }
      }
      return {
        ...state,
        toasts: state.toasts.filter((t) => t.id !== action.toastId),
      }
  }
}
function dispatch(action: Action) {
  const store = getToastStore()
  store.state = reducer(store.state, action)
  store.listeners.forEach((listener) => {
    listener(store.state)
  })
}

type Toast = Omit<ToasterToast, "id">

type ToastWithOptionalId = Toast & { id?: string }

function toast({ id: providedId, ...props }: ToastWithOptionalId) {
  const store = getToastStore()
  const id = providedId ?? genId()

  const exists = store.state.toasts.some((t) => t.id === id)

  const update = (props: ToasterToast) =>
    dispatch({
      type: "UPDATE_TOAST",
      toast: { ...props, id },
    })
  const dismiss = () => dispatch({ type: "DISMISS_TOAST", toastId: id })

  const nextToast: ToasterToast = {
    ...props,
    id,
    open: true,
    onOpenChange: (open) => {
      if (!open) dismiss()
    },
  }

  dispatch({
    type: exists ? "UPDATE_TOAST" : "ADD_TOAST",
    toast: nextToast,
  })

  return {
    id: id,
    dismiss,
    update,
  }
}

function useToast() {
  const store = getToastStore()
  const [state, setState] = React.useState<State>(store.state)

  React.useEffect(() => {
    const store = getToastStore()
    store.listeners.push(setState)
    return () => {
      const index = store.listeners.indexOf(setState)
      if (index > -1) {
        store.listeners.splice(index, 1)
      }
    }
  }, [])

  return {
    ...state,
    toast,
    dismiss: (toastId?: string) => dispatch({ type: "DISMISS_TOAST", toastId }),
  }
}

export { toast, useToast }

