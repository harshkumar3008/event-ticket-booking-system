import { Calendar, MapPin, Users, Tag } from 'lucide-react';

export default function EventCard({ event, onSelectBook }) {
  const eventDate = new Date(event.date_time);
  const isPast = eventDate <= new Date();
  const isSoldOut = event.seats_available <= 0;
  const isDisabled = isPast || isSoldOut;

  return (
    <div className="bg-white rounded-2xl border border-slate-200 shadow-sm hover:shadow-md transition flex flex-col justify-between overflow-hidden">
      <div className="p-6">
        <div className="flex items-center justify-between gap-2 mb-3">
          <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-semibold uppercase tracking-wide bg-indigo-50 text-indigo-700">
            <Tag className="w-3 h-3" />
            {event.category}
          </span>
          <span className="text-xs font-mono text-slate-400">{event.event_code}</span>
        </div>

        <h3 className="text-lg font-bold text-slate-900 mb-3 line-clamp-2">{event.name}</h3>

        <div className="space-y-2 text-sm text-slate-600">
          <div className="flex items-center gap-2">
            <MapPin className="w-4 h-4 text-slate-400 shrink-0" />
            <span>{event.venue}</span>
          </div>
          <div className="flex items-center gap-2">
            <Calendar className="w-4 h-4 text-slate-400 shrink-0" />
            <span>{eventDate.toLocaleString()}</span>
          </div>
          <div className="flex items-center gap-2">
            <Users className="w-4 h-4 text-slate-400 shrink-0" />
            <span className={isSoldOut ? 'text-rose-600 font-semibold' : ''}>
              {isSoldOut ? 'Sold Out' : `${event.seats_available} seats available`}
            </span>
          </div>
        </div>
      </div>

      <div className="px-6 py-4 bg-slate-50 border-t border-slate-100 flex items-center justify-between">
        <div>
          <p className="text-xs text-slate-500">Ticket Price</p>
          <p className="text-xl font-bold text-slate-900">${event.ticket_price.toFixed(2)}</p>
        </div>

        <button
          disabled={isDisabled}
          onClick={() => onSelectBook(event)}
          className={`px-5 py-2.5 rounded-xl font-semibold text-sm transition ${
            isDisabled
              ? 'bg-slate-200 text-slate-500 cursor-not-allowed'
              : 'bg-indigo-600 hover:bg-indigo-700 text-white shadow-sm'
          }`}
        >
          {isPast ? 'Event Started' : isSoldOut ? 'Sold Out' : 'Book Tickets'}
        </button>
      </div>
    </div>
  );
}

