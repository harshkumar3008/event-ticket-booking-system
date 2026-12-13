
import { useEffect, useState } from 'react';
import { Plus, Trash2, Edit3, PlusCircle, AlertCircle } from 'lucide-react';
import apiClient from '../api/client';

const EMPTY_FORM = {
  event_code: '',
  name: '',
  venue: '',
  category: 'concert',
  date_time: '',
  ticket_price: '',
  seats_available: '',
};

export default function AdminPanel() {
  const [events, setEvents] = useState([]);
  const [form, setForm] = useState(EMPTY_FORM);
  const [editingId, setEditingId] = useState(null);
  const [seatInputs, setSeatInputs] = useState({});
  const [error, setError] = useState('');

  const loadEvents = async () => {
    const { data } = await apiClient.get('/events');
    setEvents(data);
  };

  useEffect(() => {
    loadEvents();
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    try {
      const payload = {
        ...form,
        date_time: new Date(form.date_time).toISOString(),
        ticket_price: Number(form.ticket_price),
        seats_available: Number(form.seats_available),
      };
      if (editingId) {
        await apiClient.put(`/events/${editingId}`, payload);
      } else {
        await apiClient.post('/events', payload);
      }
      setForm(EMPTY_FORM);
      setEditingId(null);
      loadEvents();
    } catch (err) {
      const detail = err.response?.data?.detail;
      setError(Array.isArray(detail) ? detail[0]?.msg : detail || 'Failed to save event.');
    }
  };

  const handleEdit = (ev) => {
    setEditingId(ev.id);
    const localDt = new Date(ev.date_time).toISOString().slice(0, 16);
    setForm({
      event_code: ev.event_code,
      name: ev.name,
      venue: ev.venue,
      category: ev.category,
      date_time: localDt,
      ticket_price: ev.ticket_price,
      seats_available: ev.seats_available,
    });
  };

  const handleDelete = async (id) => {
    await apiClient.delete(`/events/${id}`);
    loadEvents();
  };

  const handleAddSeats = async (id) => {
    const seats = Number(seatInputs[id]);
    if (!seats || seats < 1) return;
    await apiClient.post(`/events/${id}/add-seats`, { seats });
    setSeatInputs({ ...seatInputs, [id]: '' });
    loadEvents();
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Admin Event Studio</h1>
        <p className="text-sm text-slate-500">Create, update, delete events, and allocate additional seats</p>
      </div>

      {error && (
        <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-rose-700 text-sm flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Create / Update Event Form */}
      <form
        onSubmit={handleSubmit}
        className="bg-white p-6 rounded-2xl border border-slate-200 shadow-xs grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4"
      >
        <input
          type="text"
          required
          placeholder="Event Code (e.g. EVT-101)"
          value={form.event_code}
          onChange={(e) => setForm({ ...form, event_code: e.target.value })}
          className="px-3.5 py-2.5 rounded-lg border border-slate-300 text-sm"
        />
        <input
          type="text"
          required
          placeholder="Event Name"
          value={form.name}
          onChange={(e) => setForm({ ...form, name: e.target.value })}
          className="px-3.5 py-2.5 rounded-lg border border-slate-300 text-sm"
        />
        <input
          type="text"
          required
          placeholder="Venue"
          value={form.venue}
          onChange={(e) => setForm({ ...form, venue: e.target.value })}
          className="px-3.5 py-2.5 rounded-lg border border-slate-300 text-sm"
        />
        <select
          value={form.category}
          onChange={(e) => setForm({ ...form, category: e.target.value })}
          className="px-3.5 py-2.5 rounded-lg border border-slate-300 bg-white text-sm"
        >
          <option value="concert">Concert</option>
          <option value="conference">Conference</option>
          <option value="sports">Sports</option>
          <option value="theatre">Theatre</option>
        </select>
        <input
          type="datetime-local"
          required
          value={form.date_time}
          onChange={(e) => setForm({ ...form, date_time: e.target.value })}
          className="px-3.5 py-2.5 rounded-lg border border-slate-300 text-sm"
        />
        <input
          type="number"
          min={0}
          step="0.01"
          required
          placeholder="Ticket Price ($)"
          value={form.ticket_price}
          onChange={(e) => setForm({ ...form, ticket_price: e.target.value })}
          className="px-3.5 py-2.5 rounded-lg border border-slate-300 text-sm"
        />
        <input
          type="number"
          min={0}
          required
          placeholder="Available Seats"
          value={form.seats_available}
          onChange={(e) => setForm({ ...form, seats_available: e.target.value })}
          className="px-3.5 py-2.5 rounded-lg border border-slate-300 text-sm"
        />
        <div className="flex gap-2">
          <button
            type="submit"
            className="flex-1 flex items-center justify-center gap-1.5 py-2.5 px-4 bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-semibold rounded-lg"
          >
            <Plus className="w-4 h-4" />
            {editingId ? 'Update Event' : 'Create Event'}
          </button>
          {editingId && (
            <button
              type="button"
              onClick={() => {
                setEditingId(null);
                setForm(EMPTY_FORM);
              }}
              className="px-3 py-2.5 border border-slate-300 rounded-lg text-sm"
            >
              Cancel
            </button>
          )}
        </div>
      </form>

      {/* Manage Events Table */}
      <div className="bg-white rounded-2xl border border-slate-200 overflow-x-auto shadow-xs">
        <table className="w-full text-left border-collapse">
          <thead>
            <tr className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500">
              <th className="py-3.5 px-4">Code</th>
              <th className="py-3.5 px-4">Event</th>
              <th className="py-3.5 px-4">Date</th>
              <th className="py-3.5 px-4">Price</th>
              <th className="py-3.5 px-4">Seats</th>
              <th className="py-3.5 px-4">Add Seats</th>
              <th className="py-3.5 px-4 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 text-sm">
            {events.map((ev) => (
              <tr key={ev.id} className="hover:bg-slate-50/70">
                <td className="py-3.5 px-4 font-mono text-xs">{ev.event_code}</td>
                <td className="py-3.5 px-4">
                  <div className="font-semibold text-slate-900">{ev.name}</div>
                  <div className="text-xs text-slate-500">
                    {ev.venue} • <span className="capitalize">{ev.category}</span>
                  </div>
                </td>
                <td className="py-3.5 px-4 text-slate-600">
                  {new Date(ev.date_time).toLocaleString()}
                </td>
                <td className="py-3.5 px-4 font-medium">${ev.ticket_price.toFixed(2)}</td>
                <td className="py-3.5 px-4 font-semibold">{ev.seats_available}</td>
                <td className="py-3.5 px-4">
                  <div className="flex items-center gap-1.5">
                    <input
                      type="number"
                      min={1}
                      placeholder="+50"
                      value={seatInputs[ev.id] || ''}
                      onChange={(e) => setSeatInputs({ ...seatInputs, [ev.id]: e.target.value })}
                      className="w-20 px-2.5 py-1 rounded-lg border border-slate-300 text-xs"
                    />
                    <button
                      onClick={() => handleAddSeats(ev.id)}
                      className="p-1.5 bg-emerald-50 text-emerald-700 hover:bg-emerald-100 rounded-lg"
                      title="Add Seats"
                    >
                      <PlusCircle className="w-4 h-4" />
                    </button>
                  </div>
                </td>
                <td className="py-3.5 px-4 text-right space-x-2">
                  <button
                    onClick={() => handleEdit(ev)}
                    className="p-1.5 text-indigo-600 hover:bg-indigo-50 rounded-lg"
                    title="Edit"
                  >
                    <Edit3 className="w-4 h-4" />
                  </button>
                  <button
                    onClick={() => handleDelete(ev.id)}
                    className="p-1.5 text-rose-600 hover:bg-rose-50 rounded-lg"
                    title="Delete"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
