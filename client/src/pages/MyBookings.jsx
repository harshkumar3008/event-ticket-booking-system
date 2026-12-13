
import { useEffect, useState } from 'react';
import { Calendar, Ticket, AlertCircle } from 'lucide-react';
import apiClient from '../api/client';

export default function MyBookings() {
  const [bookings, setBookings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchBookings = async () => {
    setLoading(true);
    try {
      const { data } = await apiClient.get('/bookings/me');
      setBookings(data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchBookings();
  }, []);

  const handleCancel = async (bookingId) => {
    setError('');
    try {
      await apiClient.post(`/bookings/${bookingId}/cancel`);
      fetchBookings();
    } catch (err) {
      setError(err.response?.data?.detail || 'Could not cancel booking.');
    }
  };

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-slate-900">My Bookings</h1>
        <p className="text-sm text-slate-500">Review your ticket reservations and manage cancellations</p>
      </div>

      {error && (
        <div className="mb-4 p-3 rounded-lg bg-rose-50 border border-rose-200 text-rose-700 text-sm flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {loading ? (
        <div className="text-center py-12 text-slate-500">Loading your bookings...</div>
      ) : bookings.length === 0 ? (
        <div className="text-center py-16 bg-white rounded-2xl border border-slate-200 text-slate-500">
          You have not booked any tickets yet.
        </div>
      ) : (
        <div className="space-y-4">
          {bookings.map((b) => {
            const eventStarted = b.event_date_time && new Date(b.event_date_time) <= new Date();
            const canCancel = b.status === 'confirmed' && !eventStarted;

            return (
              <div
                key={b.id}
                className="bg-white rounded-2xl border border-slate-200 p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4 shadow-xs"
              >
                <div className="space-y-1.5">
                  <div className="flex items-center gap-2.5">
                    <span
                      className={`px-2.5 py-0.5 rounded-full text-xs font-semibold uppercase ${
                        b.status === 'confirmed'
                          ? 'bg-emerald-50 text-emerald-700'
                          : 'bg-slate-100 text-slate-600'
                      }`}
                    >
                      {b.status}
                    </span>
                    {b.event_code && (
                      <span className="text-xs font-mono text-slate-400">{b.event_code}</span>
                    )}
                  </div>

                  <h3 className="text-lg font-bold text-slate-900">
                    {b.event_name || `Event #${b.event_id}`}
                  </h3>

                  <div className="flex flex-wrap items-center gap-4 text-sm text-slate-600">
                    <span className="flex items-center gap-1.5">
                      <Ticket className="w-4 h-4 text-slate-400" />
                      {b.tickets} {b.tickets === 1 ? 'ticket' : 'tickets'} •{' '}
                      <strong className="text-slate-900">${b.total_price.toFixed(2)}</strong>
                    </span>
                    {b.event_date_time && (
                      <span className="flex items-center gap-1.5">
                        <Calendar className="w-4 h-4 text-slate-400" />
                        Event: {new Date(b.event_date_time).toLocaleString()}
                      </span>
                    )}
                  </div>
                  <p className="text-xs text-slate-400">
                    Booked on {new Date(b.booked_at).toLocaleString()}
                  </p>
                </div>

                <div>
                  {canCancel && (
                    <button
                      onClick={() => handleCancel(b.id)}
                      className="px-4 py-2 rounded-xl border border-rose-200 bg-rose-50 hover:bg-rose-100 text-rose-700 text-sm font-semibold transition"
                    >
                      Cancel Booking
                    </button>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
