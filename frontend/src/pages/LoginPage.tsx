import { useForm } from "react-hook-form";
import { Link, Navigate, useLocation } from "react-router";
import { zodResolver } from "@hookform/resolvers/zod";
import { ArrowRight, Loader2 } from "lucide-react";
import { PasswordInput } from "@/components/shared/PasswordInput";
import { FormField } from "@/components/shared/shared";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { AuthOperationCancelledError } from "@/features/auth/errors";
import { loginSchema, type LoginForm } from "@/features/auth/schemas";
import { useAuth } from "@/features/auth/useAuth";
import { AuthLayout } from "@/layouts/AuthLayout";
import { HttpError } from "@/lib/http-client";

export function LoginPage() {
  const { isAuthenticated, isInitializing, login } = useAuth();
  const location = useLocation();
  const registeredEmail =
    (location.state as { registeredEmail?: string } | null)?.registeredEmail;

  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<LoginForm>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: registeredEmail ?? "", password: "" },
  });

  async function onSubmit(data: LoginForm): Promise<void> {
    try {
      await login(data);
    } catch (error) {
      if (error instanceof AuthOperationCancelledError) {
        return;
      }
      setError("root", {
        message:
          error instanceof HttpError && error.status === 401
            ? "No se pudo autenticar. Verificá tus credenciales."
            : "No se pudo iniciar sesión. Intentá nuevamente.",
      });
    }
  }

  if (isInitializing) {
    return <div>Verificando sesión...</div>;
  }

  if (isAuthenticated) {
    return <Navigate to="/dashboard" replace />;
  }

  return (
    <AuthLayout title="Bienvenido de nuevo" subtitle="Ingresá para gestionar tus sesiones.">
      <form className="login-form" onSubmit={handleSubmit(onSubmit)} noValidate>
        {registeredEmail && (
          <p role="status" className="success-note">
            Tu cuenta fue creada. Ya podés iniciar sesión.
          </p>
        )}
        <FormField label="Correo electrónico" name="email" error={errors.email?.message}>
          <Input
            id="email"
            type="email"
            autoComplete="username"
            aria-invalid={!!errors.email}
            {...register("email")}
          />
        </FormField>
        <FormField label="Contraseña" name="password" error={errors.password?.message}>
          <PasswordInput
            id="password"
            autoComplete="current-password"
            aria-invalid={!!errors.password}
            {...register("password")}
          />
        </FormField>
        {errors.root?.message && (
          <p role="alert" className="form-error">
            {errors.root.message}
          </p>
        )}
        <Button disabled={isSubmitting} type="submit" className="w-full h-10">
          {isSubmitting ? <Loader2 className="animate-spin" /> : <ArrowRight />}
          {isSubmitting ? "Iniciando sesión..." : "Iniciar sesión"}
        </Button>
      </form>
      <p className="login-footer">
        ¿No tenés cuenta? <Link to="/register">Registrate</Link>
      </p>
    </AuthLayout>
  );
}
