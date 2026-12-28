import { z } from "zod";

const emailSchema = z.string()
    .trim()
    .min(1, "El correo electrónico es obligatorio")
    .max(254, "El correo electrónico es demasiado largo")
    .pipe(z.email("El correo electrónico no es válido"));

export const loginSchema = z.object({
    email: emailSchema,
    password: z.string()
        .min(1, "La contraseña es obligatoria")
        .max(128, "La contraseña no puede superar los 128 caracteres"),
});

export type LoginForm = z.infer<typeof loginSchema>;

export const registerSchema = z.object({
    first_name: z.string()
        .trim()
        .min(2, "El nombre debe tener al menos 2 caracteres")
        .max(100, "El nombre no puede superar los 100 caracteres"),
    last_name: z.string()
        .trim()
        .min(2, "El apellido debe tener al menos 2 caracteres")
        .max(100, "El apellido no puede superar los 100 caracteres"),
    email: emailSchema,
    password: z.string()
        .min(8, "La contraseña debe tener al menos 8 caracteres")
        .max(128, "La contraseña no puede superar los 128 caracteres")
        .regex(/\p{L}/u, "La contraseña debe incluir letras y números")
        .regex(/\p{Nd}/u, "La contraseña debe incluir letras y números"),
});

export type RegisterForm = z.infer<typeof registerSchema>;
