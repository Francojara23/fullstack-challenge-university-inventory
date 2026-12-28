import type { ClassSession } from "./types";

// Schedules are always shown in the university's time zone, not the browser's.
const TIME_ZONE = "America/Argentina/Buenos_Aires";

const dayKeyFormat = new Intl.DateTimeFormat("en-CA", {
    timeZone: TIME_ZONE,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
});

const timeFormat = new Intl.DateTimeFormat("es-AR", {
    timeZone: TIME_ZONE,
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
});

const dayPartsFormat = new Intl.DateTimeFormat("es-AR", {
    timeZone: TIME_ZONE,
    weekday: "long",
    day: "numeric",
    month: "long",
});

function capitalize(value: string): string {
    return value.charAt(0).toUpperCase() + value.slice(1);
}

export function getDayParts(value: string) {
    const parts = dayPartsFormat.formatToParts(new Date(value));
    const find = (type: Intl.DateTimeFormatPartTypes): string =>
        parts.find((part) => part.type === type)?.value ?? "";

    return {
        weekday: capitalize(find("weekday")),
        day: find("day"),
        month: capitalize(find("month")),
    };
}

/** For example, "Martes 16 de abril". */
export function formatDay(value: string): string {
    const { weekday, day, month } = getDayParts(value);
    return `${weekday} ${day} de ${month.toLowerCase()}`;
}

/** For example, "11:00 a 13:00". */
export function formatSchedule(session: ClassSession): string {
    const start = timeFormat.format(new Date(session.start_datetime));
    const end = timeFormat.format(new Date(session.end_datetime));
    return `${start} a ${end}`;
}

/** Group by start day: a session that ends after midnight stays on the day it starts. */
export function groupByDay(sessions: ClassSession[]): Map<string, ClassSession[]> {
    const days = new Map<string, ClassSession[]>();
    for (const session of sessions) {
        const key = dayKeyFormat.format(new Date(session.start_datetime));
        days.set(key, [...(days.get(key) ?? []), session]);
    }
    return days;
}
