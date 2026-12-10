import type { ComponentProps } from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";
const buttonVariants = cva(
  "inline-flex cursor-pointer items-center justify-center gap-2 rounded-[7px] border px-3 py-2 text-sm disabled:opacity-50",
  {
    variants: {
      variant: {
        default: "border-line bg-panel",
        primary: "border-primary bg-primary text-white",
      },
    },
    defaultVariants: { variant: "default" },
  },
);
export function Button({
  className,
  variant,
  ...props
}: ComponentProps<"button"> & VariantProps<typeof buttonVariants>) {
  return (
    <button {...props} className={cn(buttonVariants({ variant }), className)} />
  );
}
