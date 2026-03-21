import { scoreColor } from "@/lib/api";

interface ScoreBadgeProps {
  score: number | null;
  size?: "sm" | "md" | "lg";
  label?: string;
}

export function ScoreBadge({ score, size = "md", label }: ScoreBadgeProps) {
  const sizeClasses = {
    sm: "text-lg w-12 h-12",
    md: "text-2xl w-16 h-16",
    lg: "text-4xl w-24 h-24",
  };

  const color = scoreColor(score);

  return (
    <div className="flex flex-col items-center gap-1">
      <div
        className={`${sizeClasses[size]} rounded-full border-2 border-current ${color} flex items-center justify-center font-bold`}
      >
        {score !== null ? Math.round(score) : "?"}
      </div>
      {label && (
        <span className="text-xs text-neutral-500 uppercase tracking-wider">
          {label}
        </span>
      )}
    </div>
  );
}
