import type { ReactNode } from "react";
import { GraduationCap, Inbox } from "lucide-react";
import { Button } from "@/components/ui/button";

export function Brand() {
  return (
    <div className="brand">
      <div className="brand-mark">
        <GraduationCap size={21} />
      </div>
      <div>
        <div className="brand-name">Inscripción</div>
        <div className="brand-caption">SESIONES UNIVERSITARIAS</div>
      </div>
    </div>
  );
}

export function PageHeader({
  title,
  description,
  children,
}: {
  title: string;
  description: string;
  children?: ReactNode;
}) {
  return (
    <div className="page-heading">
      <div>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
      {children && <div className="page-actions">{children}</div>}
    </div>
  );
}

export function Avatar({ firstName, lastName }: { firstName: string; lastName: string }) {
  return (
    <span className="avatar">
      {`${firstName.charAt(0)}${lastName.charAt(0)}`.toUpperCase()}
    </span>
  );
}

export function EmptyState({ title, description }: { title: string; description: string }) {
  return (
    <div className="empty-state">
      <Inbox size={30} strokeWidth={1.5} />
      <h3>{title}</h3>
      <p className="text-xs">{description}</p>
    </div>
  );
}

export function ErrorState({ message, onRetry }: { message: string; onRetry: () => void }) {
  return (
    <div role="alert" className="space-y-3 text-sm text-destructive">
      <p>{message}</p>
      <Button variant="outline" onClick={onRetry}>
        Reintentar
      </Button>
    </div>
  );
}

export function FormField({
  label,
  name,
  error,
  children,
}: {
  label: string;
  name: string;
  error?: string | undefined;
  children: ReactNode;
}) {
  return (
    <div className="form-field">
      <label htmlFor={name}>{label}</label>
      {children}
      {error && (
        <p id={`${name}-error`} role="alert" className="form-error">
          {error}
        </p>
      )}
    </div>
  );
}
