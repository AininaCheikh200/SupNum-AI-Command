import type { ReactNode } from "react";

import { TimeAgo } from "./Time";

export function PageHeader({
  title,
  description,
  actions,
  updatedAt,
  refreshing,
}: {
  title: string;
  description?: ReactNode;
  actions?: ReactNode;
  updatedAt?: number | null;
  refreshing?: boolean;
}) {
  return (
    <header className="page-header">
      <div className="page-header__main">
        <h1>{title}</h1>
        {description ? <div className="page-header__description">{description}</div> : null}
      </div>
      <div className="page-header__aside">
        {actions}
        {updatedAt ? (
          <span className="page-header__updated">
            Updated <TimeAgo value={new Date(updatedAt).toISOString()} />
            {refreshing ? " · refreshing" : ""}
          </span>
        ) : null}
      </div>
    </header>
  );
}
