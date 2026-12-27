from datetime import timedelta
from django.core.exceptions import ValidationError
from django.db import models
from config.settings import AUTH_USER_MODEL


class Reward(models.Model):
    """ Вознаграждения: (например, «чашка кофе», «серия сериала», «сигара»)."""

    name = models.CharField('Название', max_length=100, unique=True)
    description = models.TextField("Описание", blank=True, null=True)

    class Meta:
        verbose_name = 'Вознаграждение'
        verbose_name_plural = 'Вознаграждения'

    def __str__(self):
        return self.name


class Habit(models.Model):
    """ Основная модель привычки. is_pleasant = False — полезная; True — приятная."""

    user = models.ForeignKey(AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='habits',
                             verbose_name='Пользователь')
    reward = models.ForeignKey(Reward, null=True, blank=True, on_delete=models.SET_NULL,
                               related_name='habits_with_reward', verbose_name='Вознаграждение')

    place = models.CharField('Место', max_length=100)
    time = models.TimeField('Время выполнения')
    action = models.CharField('Действие', max_length=100)
    is_pleasant = models.BooleanField('Приятная привычка', default=False)
    periodicity = models.PositiveSmallIntegerField('Периодичность (в днях)', default=1)
    execution_time = models.DurationField('Время на выполнение', default=timedelta(minutes=2))
    is_public = models.BooleanField('Публичная', default=False)

    class Meta:
        verbose_name = 'Привычка'
        verbose_name_plural = 'Привычки'
        ordering = ('time',)

    def clean(self):
        errors = {}

        if self.is_pleasant:
            if self.reward:
                errors.setdefault('reward', 'У приятной привычки не может быть вознаграждения.')

        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.action} ({self.time} в {self.place})'


class HabitRelation(models.Model):
    """Связь «полезная привычка → приятная привычка» """

    useful_habit = models.OneToOneField(
        Habit,
        on_delete=models.CASCADE,
        related_name='pleasant_reward_habit',
        limit_choices_to={'is_pleasant': False},
        verbose_name='Полезная привычка',
    )
    pleasant_habit = models.ForeignKey(
        Habit,
        on_delete=models.SET_NULL,
        null=True,
        limit_choices_to={'is_pleasant': True},
        related_name='rewarded_useful_habits',
        verbose_name='Приятная привычка (награда)',
    )
    created_at = models.DateTimeField('Дата создания связи', auto_now_add=True)

    class Meta:
        verbose_name = 'Связь привычки'
        verbose_name_plural = 'Связи привычек'

    def clean(self):

        if self.pleasant_habit and self.pleasant_habit.user_id != self.useful_habit.user_id:
            raise ValidationError('Приятная привычка должна принадлежать тому же пользователю.')

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.useful_habit} → {self.pleasant_habit}'
