import type { ComponentProps } from "react";
import { cva } from "class-variance-authority";
import { cn } from "@/lib/utils";
const buttonVariants = cva(
  "action inline-flex items-center gap-2 disabled:opacity-50",
);
export function Button({ className, ...props }: ComponentProps<"button">) {
  return <button {...props} className={cn(buttonVariants(), className)} />;
}
