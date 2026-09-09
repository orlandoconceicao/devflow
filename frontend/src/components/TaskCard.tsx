import { CalendarDays, MessageSquare, Paperclip, UserRound } from 'lucide-react';
import type { CSSProperties } from 'react';
import type { Task } from '../types';
import { formatDate } from '../utils/format';
export function TaskCard({ task, onOpen }: { task: Task; onOpen: () => void }) {
  return (
    <article
      className="task-card"
      draggable
      onDragStart={(e) => e.dataTransfer.setData('task-id', String(task.id))}
      onClick={onOpen}
    >
      {task.labels.length > 0 && (
        <div className="task-label-list">
          {task.labels.slice(0, 2).map((l) => (
            <span key={l.id} style={{ '--label-color': l.color } as CSSProperties}>
              {l.name}
            </span>
          ))}
          {task.labels.length > 2 && <span>+{task.labels.length - 2}</span>}
        </div>
      )}
      <h3>{task.title}</h3>
      <div className="task-card-meta">
        <span className={`priority priority-${task.priority.toLowerCase()}`}>{task.priority}</span>
        {task.is_overdue && <b className="overdue">Atrasada</b>}
      </div>
      <footer>
        <span className="task-card-counts">
          {task.due_date && (
            <>
              <CalendarDays size={14} />
              {formatDate(task.due_date)}
            </>
          )}
        </span>
        <span>
          <MessageSquare size={14} />
          {task.comments_count}
          <Paperclip size={14} />
          {task.attachments_count}
        </span>
        {task.assignees.length > 0 && (
          <span className="task-assignees" title={task.assignees.map((a) => a.user.email).join(', ')}>
            <UserRound size={13} />
            {task.assignees.length > 1 ? task.assignees.length : task.assignees[0].user.first_name?.[0] || 'U'}
          </span>
        )}
      </footer>
    </article>
  );
}
