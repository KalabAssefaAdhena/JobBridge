from accounts.tests.factories import UserFactory
from application_tracking.models import JobAdvert, JobApplication

from .factories import JobAdvertFactory, fake, JobApplicationFactory
from django.test.client import Client
from django.urls import reverse
from django.contrib.messages import get_messages
import pytest

from application_tracking.enums import ApplicationStatus
from django.core.files.uploadedfile import SimpleUploadedFile

pytestmark = pytest.mark.django_db

def test_list_adverts(client: Client, user_instance):
    JobAdvertFactory.create_batch(20, created_by=user_instance, deadline=fake.future_date(end_date='+30d'))
    JobAdvertFactory.create_batch(5, created_by=user_instance, deadline=fake.past_date())
    url = reverse('home')
    response = client.get(url)
    assert response.status_code == 200
    assert 'job_adverts' in response.context
    paginated_adverts = response.context['job_adverts']
    assert paginated_adverts.paginator.count == 20
    assert len(paginated_adverts.object_list) == 10

def test_retrieve_advert(client: Client, user_instance):
    advert = JobAdvertFactory(created_by=user_instance)
    url = reverse('job_advert', kwargs={'advert_id': advert.id})
    response = client.get(url)
    assert response.status_code == 200
    assert 'job_advert' in response.context
    assert 'application_form' in response.context

def test_create_advert(authenticate_user_client):
    client, user = authenticate_user_client
    url = reverse('create_advert')
    request_data = {
        'title': 'Title',
        'company_name': 'Kalab Inc.',
        'employment_type': 'full_time',
        'experience_level': 'senior',
        'job_type': 'Remote',
        'deadline': '2026-12-31',
        'description': 'This is a description',
        'skills': 'Python, Django',
        'location': 'Remote',
        'is_published': True,
    }
    response = client.post(url, data=request_data)
    assert response.status_code == 302
    assert JobAdvert.objects.count() == 1
    assert JobAdvert.objects.filter(created_by=user).count() == 1

    messages = list(get_messages(response.wsgi_request))
    assert len(messages) == 1
    assert messages[0].level_tag == "success"
    

def test_delete_advert(authenticate_user_client):
    client, user = authenticate_user_client
    advert = JobAdvertFactory(created_by=user)
    url = reverse('delete_advert', kwargs={'advert_id': advert.id})
    response = client.post(url)
    assert response.status_code == 302
    assert response.url == reverse('my_jobs')

    messages = list(get_messages(response.wsgi_request))
    assert len(messages) == 1
    assert messages[0].level_tag == "success"

    assert JobAdvert.objects.count() == 0

def test_edit_advert(authenticate_user_client):
    client, user = authenticate_user_client
    advert: JobAdvert = JobAdvertFactory(created_by=user, title='Old Title', company_name='Old Company')
    url = reverse('update_advert', kwargs={'advert_id': advert.id})
    request_data = {
        'title': 'Updated Title',
        'company_name': 'Kalab Inc.',
        'employment_type': 'full_time',
        'experience_level': 'senior',
        'job_type': 'Remote',
        'deadline': '2026-12-31',
        'description': 'This is a description',
        'skills': 'Python, Django',
        'location': 'Remote',
        'is_published': True,
    }
    response = client.post(url, data=request_data)
    assert response.status_code == 302
    assert response.url == reverse('job_advert', kwargs={'advert_id': advert.id})

    messages = list(get_messages(response.wsgi_request))
    assert len(messages) == 1
    assert messages[0].level_tag == "success"

    advert.refresh_from_db()
    assert advert.title == 'Updated Title'
    assert advert.company_name == 'Kalab Inc.'



def test_get_my_applications(authenticate_user_client):
    client, user = authenticate_user_client
    JobApplicationFactory.create_batch(5, email=user.email, job_advert = JobAdvertFactory(created_by=UserFactory()))
    JobApplicationFactory.create_batch(10, email='random@example.com', job_advert = JobAdvertFactory(created_by=UserFactory()))

    url = reverse('my_applications')
    response = client.get(url)
    assert response.status_code == 200
    assert 'my_applications' in response.context
    assert len(response.context['my_applications'].object_list) == 5

def test_get_my_jobs(authenticate_user_client):
    client, user = authenticate_user_client
    JobAdvertFactory.create_batch(5, created_by=user)
    JobAdvertFactory.create_batch(3, created_by=UserFactory())
    url = reverse('my_jobs')
    response = client.get(url)

    assert response.status_code == 200
    assert 'my_jobs' in response.context
    assert len(response.context['my_jobs'].object_list) == 5
    


def test_apply_for_a_job(client, user_instance):
    advert = JobAdvertFactory(created_by=user_instance)
    url = reverse('apply_for_job', kwargs={'advert_id': advert.id})
    cv = SimpleUploadedFile("cv.pdf", b"file_content", content_type="application/pdf")

    request_data = {
        'name': 'John Doe',
        'email': 'random@example.com',
        'portfolio': 'https://www.youtube.com/watch?v=6CATb-G22xY&t=14208s',
        'cv': cv,
    }
    response = client.post(url, data=request_data)
    assert response.status_code == 302
    assert response.url == reverse('job_advert', kwargs={'advert_id': advert.id})

    messages = list(get_messages(response.wsgi_request))
    assert len(messages) == 1
    assert messages[0].level_tag == "success"

    application = JobApplication.objects.filter(email=request_data['email']).first()
    assert application.name == request_data['name']
    assert application.cv.name.endswith('.pdf')

    application.cv.delete(save=False)



def test_apply_for_jobs_using_duplicate_email(client, user_instance):
    advert = JobAdvertFactory(created_by=user_instance)
    application = JobApplicationFactory(job_advert=advert,email='random@example.com')
    url = reverse('apply_for_job', kwargs={'advert_id': advert.id})
    cv = SimpleUploadedFile("cv.pdf", b"file_content", content_type="application/pdf")

    request_data = {
        'name': 'John Doe',
        'email': application.email,
        'portfolio': 'https://www.youtube.com/watch?v=6CATb-G22xY&t=14208s',
        'cv': cv,
    }
    response = client.post(url, data=request_data)
    assert response.status_code == 302
    assert response.url == reverse('job_advert', kwargs={'advert_id': advert.id})

    messages = list(get_messages(response.wsgi_request))
    assert len(messages) == 1
    assert messages[0].level_tag == "error"

    assert JobApplication.objects.filter(email=application.email, job_advert=advert.id).count() == 1



def test_decide_application_authorised(authenticate_user_client):
    client, user = authenticate_user_client
    advert = JobAdvertFactory(created_by=user)
    job_application = JobApplicationFactory(job_advert=advert, email='random@gmail.com', status=ApplicationStatus.APPLIED)
    url = reverse('decide', kwargs={'job_application_id': job_application.id})
    request_data = {
        'status': 'INTERVIEW',
    }
    response = client.post(url, data=request_data)
    assert response.status_code == 302
    assert response.url == reverse('advert_applications', kwargs={'advert_id': advert.id})

    job_application.refresh_from_db()
    assert job_application.status == request_data['status']


def test_decide_application_unauthorised(authenticate_user_client):
    client, _ = authenticate_user_client
    advert = JobAdvertFactory(created_by=UserFactory())
    job_application = JobApplicationFactory(job_advert=advert, email='random@gmail.com', status=ApplicationStatus.APPLIED)
    url = reverse('decide', kwargs={'job_application_id': job_application.id})
    request_data = {
        'status': 'INTERVIEW',
    }
    response = client.post(url, data=request_data)
    assert response.status_code == 403
    job_application.refresh_from_db()
    assert job_application.status == ApplicationStatus.APPLIED


def test_get_applicants_for_an_advert(authenticate_user_client):
    client, user = authenticate_user_client
    
    advert1 = JobAdvertFactory(created_by=user)
    JobApplicationFactory.create_batch(5, job_advert=advert1, email='random@gmail.com')
    
    advert2 = JobAdvertFactory(created_by=user)
    JobApplicationFactory.create_batch(2, job_advert=advert2, email='randomrandom@gmail.com')

    url = reverse('advert_applications', kwargs={'advert_id': advert2.id})
    
    response = client.get(url)
    assert response.status_code == 200
    assert 'applications' in response.context
    assert len(response.context['applications'].object_list) == 2


def test_search():
    ...