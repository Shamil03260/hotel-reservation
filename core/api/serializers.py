from rest_framework import serializers
from django.utils import timezone
from core.models import Hotel, Room, Reservation


class HotelSerializer(serializers.ModelSerializer):

    room_count = serializers.IntegerField(read_only=True)
    average_rating = serializers.FloatField(read_only=True)

    class Meta:
        model = Hotel
        fields = '__all__'


class ReservationSerializer(serializers.ModelSerializer):

    class Meta:
        model = Reservation
        fields = [
            'id',
            'room',
            'check_in',
            'check_out',
            'total_price',
            'status',
            'created_at'
        ]

        read_only_fields = [
            'id',
            'total_price',
            'status',
            'created_at'
        ]

    def validate(self, data):

        check_in = data.get(
            'check_in',
            self.instance.check_in if self.instance else None
        )

        check_out = data.get(
            'check_out',
            self.instance.check_out if self.instance else None
        )

        room = data.get(
            'room',
            self.instance.room if self.instance else None
        )

        if check_in < timezone.localdate():
            raise serializers.ValidationError(
                'Check-in tarixi keçmişdə ola bilməz.'
            )

        if check_out <= check_in:
            raise serializers.ValidationError(
                'Check-out tarixi check-in tarixindən sonra olmalıdır.'
            )

        if not room.is_available:
            raise serializers.ValidationError(
                'Bu otaq hazırda rezervasiya üçün bağlıdır.'
            )

        reservations = Reservation.objects.filter(
            room=room
        ).exclude(
            status='cancelled'
        ).filter(
            check_in__lt=check_out,
            check_out__gt=check_in
        )

        if self.instance:
            reservations = reservations.exclude(
                id=self.instance.id
            )

        if reservations.exists():
            raise serializers.ValidationError(
                'Bu otaq seçilmiş tarixlərdə artıq rezervasiya edilib.'
            )

        return data

    def create(self, validated_data):

        room = validated_data['room']
        check_in = validated_data['check_in']
        check_out = validated_data['check_out']

        nights = (check_out - check_in).days

        total_price = nights * room.price_per_night

        return Reservation.objects.create(
            user=self.context['request'].user,
            total_price=total_price,
            **validated_data
        )

    def update(self, instance, validated_data):

        room = validated_data.get('room', instance.room)
        check_in = validated_data.get('check_in', instance.check_in)
        check_out = validated_data.get('check_out', instance.check_out)

        nights = (check_out - check_in).days

        instance.room = room
        instance.check_in = check_in
        instance.check_out = check_out
        instance.total_price = nights * room.price_per_night

        instance.save()

        return instance