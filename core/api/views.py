from rest_framework import generics, mixins, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from django.db.models import Count, Avg
from core.models import Hotel, Reservation
from . import serializers
from rest_framework.generics import ListCreateAPIView 
from .serializers import HotelSerializer, ReservationSerializer



class HotelListView(mixins.ListModelMixin, generics.GenericAPIView):

    serializer_class = serializers.HotelSerializer

    def get_queryset(self):
        return Hotel.objects.filter(
            is_active=True
        ).annotate(
            room_count=Count('rooms'),
            average_rating=Avg('reviews__rating')
        ).order_by('-rating')

    def get(self, request, *args, **kwargs):
        hotels = self.get_queryset()
        serializer = self.get_serializer(hotels, many=True)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )


class HotelDetailView(mixins.RetrieveModelMixin, generics.GenericAPIView):

    serializer_class = serializers.HotelSerializer

    def get_queryset(self):
        return Hotel.objects.filter(
            is_active=True
        ).annotate(
            room_count=Count('rooms'),
            average_rating=Avg('reviews__rating')
        )

    def get(self, request, *args, **kwargs):
        hotel = self.get_object()
        serializer = self.get_serializer(hotel)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )


class ReservationListCreateView(APIView):

    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request):

        reservations = Reservation.objects.filter(
            user=request.user
        )

        serializer = serializers.ReservationSerializer(
            reservations,
            many=True
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

    def post(self, request):

        serializer = serializers.ReservationSerializer(
            data=request.data,
            context={'request': request}
        )

        if serializer.is_valid():
            serializer.save()

            return Response(
                serializer.data,
                status=status.HTTP_201_CREATED
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


class ReservationDetailView(APIView):

    permission_classes = [IsAuthenticated]

    def get_object(self, pk, user):

        try:
            return Reservation.objects.get(
                id=pk,
                user=user
            )
        except Reservation.DoesNotExist:
            return None

    def get(self, request, pk):

        reservation = self.get_object(pk, request.user)

        if reservation is None:
            return Response(
                {'error': 'Rezervasiya tapılmadı.'},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = serializers.ReservationSerializer(reservation)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

    def patch(self, request, pk):

        reservation = self.get_object(pk, request.user)

        if reservation is None:
            return Response(
                {'error': 'Rezervasiya tapılmadı.'},
                status=status.HTTP_404_NOT_FOUND
            )

        if reservation.status == 'cancelled':
            return Response(
                {'error': 'Ləğv edilmiş rezervasiyanı dəyişmək olmaz.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = serializers.ReservationSerializer(
            reservation,
            data=request.data,
            partial=True,
            context={'request': request}
        )

        if serializer.is_valid():
            serializer.save()

            return Response(
                serializer.data,
                status=status.HTTP_200_OK
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    def delete(self, request, pk):

        reservation = self.get_object(pk, request.user)

        if reservation is None:
            return Response(
                {'error': 'Rezervasiya tapılmadı.'},
                status=status.HTTP_404_NOT_FOUND
            )

        if reservation.status == 'cancelled':
            return Response(
                {'error': 'Bu rezervasiya artıq ləğv edilib.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        reservation.status = 'cancelled'
        reservation.save()

        return Response(
            {'message': 'Rezervasiya uğurla ləğv edildi.'},
            status=status.HTTP_200_OK
        )


class APIRootView(generics.GenericAPIView):

    def get(self, request):
        return Response(
            {
                'hotels': '/api/hotels/',
                'hotel_detail': '/api/hotels/1/',
                'reservations': '/api/reservations/',
                'reservation_detail': '/api/reservations/1/',
            },
            status=status.HTTP_200_OK
        )