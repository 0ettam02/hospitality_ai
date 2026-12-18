import { Slot } from "@radix-ui/react-slot"
import { cva, type VariantProps } from "class-variance-authority"
import type { ComponentProps } from "react"

const buttonVariants = cva("btn inline-flex items-center justify-center gap-2 font-medium transition-colors disabled:pointer-events-none disabled:opacity-50", {
  variants: { variant: { default: "primary", outline: "outline-btn", ghost: "ghost", danger: "danger" } },
  defaultVariants: { variant: "default" }
})
export function Button({ className, variant, asChild = false, ...props }: ComponentProps<"button"> & VariantProps<typeof buttonVariants> & { asChild?: boolean }) {
  const Comp = asChild ? Slot : "button"
  return <Comp data-slot="button" className={buttonVariants({ variant, className })} {...props} />
}
