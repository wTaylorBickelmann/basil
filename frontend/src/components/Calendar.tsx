import { useState } from 'react';
import { useLiveQuery } from 'dexie-react-hooks';
import { format, startOfWeek, addDays, addWeeks, subWeeks, isToday } from 'date-fns';
import { db } from '../lib/db';
import '../styles/Calendar.css';

function Calendar() {
  const [currentWeekStart, setCurrentWeekStart] = useState(
    startOfWeek(new Date(), { weekStartsOn: 0 })
  );

  const events = useLiveQuery(
    () => db.events.toArray().then(all => all.filter(e => !e.deleted_at)),
    []
  );

  const blocks = useLiveQuery(
    () => db.blocks.toArray().then(all => all.filter(b => !b.deleted_at)),
    []
  );

  const weekDays = Array.from({ length: 7 }, (_, i) => addDays(currentWeekStart, i));

  function nextWeek() {
    setCurrentWeekStart(addWeeks(currentWeekStart, 1));
  }

  function prevWeek() {
    setCurrentWeekStart(subWeeks(currentWeekStart, 1));
  }

  function goToToday() {
    setCurrentWeekStart(startOfWeek(new Date(), { weekStartsOn: 0 }));
  }

  const hours = Array.from({ length: 24 }, (_, i) => i);

  return (
    <div className="calendar">
      <div className="calendar-header">
        <div className="calendar-nav">
          <button onClick={prevWeek}>&larr;</button>
          <button onClick={goToToday}>Today</button>
          <button onClick={nextWeek}>&rarr;</button>
        </div>
        <h1>{format(currentWeekStart, 'MMMM yyyy')}</h1>
      </div>

      <div className="calendar-grid">
        <div className="calendar-timeline">
          <div className="timeline-header"></div>
          {hours.map((hour) => (
            <div key={hour} className="timeline-hour">
              {format(new Date().setHours(hour, 0), 'ha')}
            </div>
          ))}
        </div>

        {weekDays.map((day) => (
          <div key={day.toISOString()} className="calendar-day-column">
            <div className={`day-header ${isToday(day) ? 'today' : ''}`}>
              <div className="day-name">{format(day, 'EEE')}</div>
              <div className="day-number">{format(day, 'd')}</div>
            </div>

            <div className="day-content">
              {hours.map((hour) => (
                <div key={hour} className="hour-slot"></div>
              ))}

              {/* Render events and blocks for this day */}
              {events?.filter((event) => {
                const eventDate = new Date(event.start);
                return eventDate.toDateString() === day.toDateString();
              }).map((event) => (
                <div
                  key={event.id}
                  className="calendar-event"
                  style={{
                    top: `${(new Date(event.start).getHours() * 60 + new Date(event.start).getMinutes()) / 60 * 60}px`,
                    height: `${(new Date(event.end).getTime() - new Date(event.start).getTime()) / (1000 * 60) * 1}px`,
                  }}
                >
                  <div className="event-title">{event.title}</div>
                </div>
              ))}

              {blocks?.filter((block) => {
                const blockDate = new Date(block.start);
                return blockDate.toDateString() === day.toDateString();
              }).map((block) => (
                <div
                  key={block.id}
                  className={`calendar-block ${block.completed_at ? 'completed' : ''}`}
                  style={{
                    top: `${(new Date(block.start).getHours() * 60 + new Date(block.start).getMinutes()) / 60 * 60}px`,
                    height: `${(new Date(block.end).getTime() - new Date(block.start).getTime()) / (1000 * 60) * 1}px`,
                  }}
                >
                  <div className="block-title">{block.title}</div>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export default Calendar;
