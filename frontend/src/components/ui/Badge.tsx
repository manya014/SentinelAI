import { HTMLAttributes, forwardRef } from "react"
import { cn } from "../../lib/utils"

export interface BadgeProps extends HTMLAttributes<HTMLDivElement> {
  variant?: "default" | "secondary" | "destructive" | "outline" | "success" | "warning";
}

const Badge = forwardRef<HTMLDivElement, BadgeProps>(
  ({ className, variant = "default", ...props }, ref) => {
    const variants = {
      default: "border-transparent bg-primary text-primaryForeground hover:bg-primary/80",
      secondary: "border-transparent bg-secondary text-secondaryForeground hover:bg-secondary/80",
      destructive: "border-transparent bg-destructive text-destructiveForeground hover:bg-destructive/80",
      success: "border-transparent bg-success text-white hover:bg-success/80",
      warning: "border-transparent bg-warning text-white hover:bg-warning/80",
      outline: "text-foreground",
    }
    
    return (
      <div
        ref={ref}
        className={cn(
          "inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold transition-colors focus:outline-none focus:ring-2 focus:ring-ring focus:ring-offset-2",
          variants[variant],
          className
        )}
        {...props}
      />
    )
  }
)
Badge.displayName = "Badge"

export { Badge }
