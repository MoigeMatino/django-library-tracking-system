from celery import shared_task, group
from .models import Loan, Reminder
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from django.db import transaction
from django.db.utils import IntegrityError

@shared_task
def send_loan_notification(loan_id):    
    loan = Loan.objects.get(id=loan_id)
    member_email = loan.member.user.email
    book_title = loan.book.title
    send_mail(
        subject='Book Loaned Successfully',
        message=f'Hello {loan.member.user.username},\n\nYou have successfully loaned "{book_title}".\nPlease return it by the due date.',
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[member_email],
        fail_silently=False,
    )
    




@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, retry_jitter=True)
def check_overdue_loans(self):
    overdue_loan_ids = Loan.objects.filter(
        is_returned=False,
        due_date__lt=timezone.now().date()
    ).values_list('id', flat=True)
    
    # for loan_id in overdue_loan_ids:
    #     send_overdue_loans_notification(loan_id)
        
    group(
        send_overdue_loans_notification.s(loan_id)
        for loan_id in overdue_loan_ids
    ).apply_async()
        
        
@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, retry_jitter=True)
def send_overdue_loans_notification(self, loan_id):
    try:
        loan = Loan.objects.select_related('book', 'member__user').get(loan_id)
    except Loan.DoesNotExist:
        return
    
    try:
        with transaction.atomic():
            reminder, _ = Reminder.objects.select_for_update().get_or_create(loan=loan, reminder_type='overdue')
            if reminder.sent_at is not None:
                return
    except IntegrityError:
        return
    
    try:
        send_mail(
                subject='Book Loan due',
                message=f'Hello {loan.member.user.username},\n\nYou have a due loan on book "{loan.book.title}".\nPlease return it by the due date.{loan.due_date}',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[loan.member.user.email],
                fail_silently=False,
            )
    except Exception as e:
        self.retry(exc=e)
        
    reminder.sent_at = timezone.now()
    reminder.save(update_fields='sent_at')
    
    
    

