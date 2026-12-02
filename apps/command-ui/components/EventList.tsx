import { EmptyState } from "@/components/StateViews";
import { StatusBadge } from "@/components/StatusBadge";
import { TimeAgo } from "@/components/Time";
import { truncate } from "@/lib/format";
import { eventTone } from "@/lib/status";
import type { EventItem } from "@/lib/api/types";

export function EventList({
  events,
  emptyTitle = "No events",
  emptyDescription = "The bridge has not reported any events for this view.",
  limit,
}: {
  events: EventItem[];
  emptyTitle?: string;
  emptyDescription?: string;
  limit?: number;
}) {
  const visible = typeof limit === "number" ? events.slice(0, limit) : events;
  if (visible.length === 0) {
    return <EmptyState title={emptyTitle} description={emptyDescription} />;
  }
  return (
    <ol className="event-list">
      {visible.map((event, index) => (
        <li className="event" key={event.id ?? `${event.at ?? "event"}-${index}`}>
          <div className="event__meta">
            <StatusBadge
              value={event.severity ?? event.type}
              tone={eventTone(event.severity)}
              label={event.severity ?? undefined}
              compact
            />
            <TimeAgo value={event.at} />
          </div>
          <div className="event__body">
            <p className="event__message">
              {truncate(event.message ?? event.type ?? "Event", 400)}
            </p>
            <p className="event__links">
              {event.actor ? <span>Actor: {event.actor}</span> : null}
              {event.taskId ? <span>Task: {event.taskId}</span> : null}
              {event.workerId ? <span>Worker: {event.workerId}</span> : null}
              {event.type ? <span>Type: {event.type}</span> : null}
            </p>
          </div>
        </li>
      ))}
    </ol>
  );
}
