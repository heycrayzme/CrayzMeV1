# CRAYZME — External Booking Handoff & User-Confirmed Booking

- **MVP Policy**: All hosted experience bookings occur directly on the external provider's website. CRAYZME never processes payment cards or claims live slot availability.
- **Handoff Flow**:
  1. `Book Experience` validates `http(s)` URL and calls `POST /api/v1/me/experiences/{experience_id}/booking-link-opened`, setting `booking_status = BOOKING_LINK_OPENED` and emitting `EXTERNAL_PROVIDER_LINK_OPENED`.
  2. Opening the link never marks a booking confirmed.
  3. Returning users may click **I've already booked this** (`POST /api/v1/me/journey/record-booking`), setting `booking_status = USER_CONFIRMED` and labeling it **"Booking recorded by you."**
  4. `PROVIDER_CONFIRMED` is reserved exclusively for genuine trusted provider confirmations.
