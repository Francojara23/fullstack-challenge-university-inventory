import type { ReactNode } from "react";
import { GraduationCap } from "lucide-react";

export function AuthLayout({
  title,
  subtitle,
  children,
}: {
  title: string;
  subtitle: string;
  children: ReactNode;
}) {
  return (
    <div className="login-page">
      <div className="login-wrap">
        <div className="login-brand">
          <span className="brand-mark">
            <GraduationCap size={24} />
          </span>
          Inscripción Universitaria
        </div>
        <h1>{title}</h1>
        <p className="login-subtitle">{subtitle}</p>
        {children}
      </div>
    </div>
  );
}
