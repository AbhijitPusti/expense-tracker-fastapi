import { CATEGORIES } from "../api/expenses";
import type { ExpenseFilters } from "../api/expenses";

type Props = {
  filters: ExpenseFilters;
  onChange: (filters: ExpenseFilters) => void;
};

export function Filters({ filters, onChange }: Props) {
  // Copy the current filters and replace only the one that changed.
  const change = (changes: Partial<ExpenseFilters>) => onChange({ ...filters, ...changes });

  return (
    <fieldset className="panel filters">
      <legend className="visually-hidden">Filter expenses</legend>
      <label>
        Period
        <select
          value={filters.period}
          onChange={(event) =>
            change({ period: event.target.value as ExpenseFilters["period"] })
          }
        >
          <option value="">All time</option>
          <option value="week">Last 7 days</option>
          <option value="month">Last 30 days</option>
          <option value="3months">Last 90 days</option>
          <option value="custom">Custom dates</option>
        </select>
      </label>
      {filters.period === "custom" && (
        <>
          <label>
            From
            <input
              type="date"
              value={filters.startDate}
              onChange={(event) => change({ startDate: event.target.value })}
            />
          </label>
          <label>
            To
            <input
              type="date"
              value={filters.endDate}
              onChange={(event) => change({ endDate: event.target.value })}
            />
          </label>
        </>
      )}
      <label>
        Show category
        <select
          value={filters.category}
          onChange={(event) =>
            change({ category: event.target.value as ExpenseFilters["category"] })
          }
        >
          <option value="">All categories</option>
          {CATEGORIES.map((name) => (
            <option key={name}>{name}</option>
          ))}
        </select>
      </label>
    </fieldset>
  );
}
