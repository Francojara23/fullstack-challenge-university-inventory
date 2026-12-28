import { useForm } from "react-hook-form";
import { Link, Navigate, useNavigate } from "react-router";
import { zodResolver } from "@hookform/resolvers/zod";
import { ArrowRight, Loader2 } from "lucide-react";
import { PasswordInput } from "@/components/shared/PasswordInput";
import { FormField } from "@/components/shared/shared";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { register as registerStudent } from "@/features/auth/api";
import { registerSchema, type RegisterForm } from "@/features/auth/schemas";
import { useAuth } from "@/features/auth/useAuth";
import { AuthLayout } from "@/layouts/AuthLayout";
import { HttpError } from "@/lib/http-client";

export function RegisterPage() {
  const { isAuthenticated, isInitializing } = useAuth();
  const navigate = useNavigate();

  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<RegisterForm>({
    resolver: zodResolver(registerSchema),
    defaultValues: { first_name: "", last_name: "", email: "", password: "" },
  });

  async function onSubmit(data: RegisterForm): Promise<void> {
    try {
      const student = await registerStudent(data);
      await navigate("/login", { state: { registeredEmail: student.email } });
    } catch (error) {
      if (error instanceof HttpError && error.status === 409) {
        setError("email", { message: "El correo electrónico ya está registrado" });
        return;
      }
      setError("root", {
        message:
          error instanceof HttpError && error.status === 422
            ? "Algún dato no es válido. Revisá el formulario."
            : "No se pudo crear la cuenta. Intentá nuevamente.",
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
    <AuthLayout title="Creá tu cuenta" subtitle="Registrate para inscribirte en las sesiones.">
      <form className="login-form" onSubmit={handleSubmit(onSubmit)} noValidate>
        <FormField label="Nombre" name="first_name" error={errors.first_name?.message}>
          <Input
            id="first_name"
            autoComplete="given-name"
            aria-invalid={!!errors.first_name}
            {...register("first_name")}
          />
        </FormField>
        <FormField label="Apellido" name="last_name" error={errors.last_name?.message}>
          <Input
            id="last_name"
            autoComplete="family-name"
            aria-invalid={!!errors.last_name}
            {...register("last_name")}
          />
        </FormField>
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
            autoComplete="new-password"
            placeholder="Mínimo 8 caracteres, con letras y números"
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
          {isSubmitting ? "Creando cuenta..." : "Crear cuenta"}
        </Button>
      </form>
      <p className="login-footer">
        ¿Ya tenés cuenta? <Link to="/login">Iniciá sesión</Link>
      </p>
    </AuthLayout>
  );
}
