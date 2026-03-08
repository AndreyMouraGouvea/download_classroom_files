import os
import io
import pickle

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
from google.auth.transport.requests import Request

SCOPES = [
    "https://www.googleapis.com/auth/classroom.courses.readonly",
    "https://www.googleapis.com/auth/classroom.courseworkmaterials.readonly",
    "https://www.googleapis.com/auth/classroom.student-submissions.students.readonly",
    "https://www.googleapis.com/auth/drive.readonly"
]


def autenticar():

    creds = None

    if os.path.exists("token.pickle"):
        with open("token.pickle", "rb") as token:
            creds = pickle.load(token)

    if not creds or not creds.valid:

        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())

        else:

            flow = InstalledAppFlow.from_client_secrets_file(
                "credentials.json",
                SCOPES
            )

            creds = flow.run_local_server(port=0)

        with open("token.pickle", "wb") as token:
            pickle.dump(creds, token)

    return creds


def baixar_arquivo(drive_service, file_id, file_name, pasta):

    try:

        request = drive_service.files().get_media(fileId=file_id)

        caminho = os.path.join(pasta, file_name)

        fh = io.FileIO(caminho, "wb")

        downloader = MediaIoBaseDownload(fh, request)

        done = False

        while not done:

            status, done = downloader.next_chunk()

            if status:
                print(f"{file_name} -> {int(status.progress()*100)}%")

    except Exception as e:

        print("Erro ao baixar:", file_name, e)


def escolher_curso(classroom):

    cursos = classroom.courses().list().execute().get("courses", [])

    print("\nCursos disponíveis:\n")

    for i, curso in enumerate(cursos):

        print(f"{i} - {curso['name']}")

    escolha = int(input("\nDigite o número do curso: "))

    return cursos[escolha]


def baixar_materiais(classroom, drive, course_id, pasta):

    materiais = classroom.courses().courseWorkMaterials().list(
        courseId=course_id
    ).execute().get("courseWorkMaterial", [])

    pasta_materiais = os.path.join(pasta, "Materiais")

    os.makedirs(pasta_materiais, exist_ok=True)

    for material in materiais:

        if "materials" not in material:
            continue

        for item in material["materials"]:

            if "driveFile" in item:

                file_id = item["driveFile"]["driveFile"]["id"]

                file_name = item["driveFile"]["driveFile"]["title"]

                print("\nBaixando material:", file_name)

                baixar_arquivo(
                    drive,
                    file_id,
                    file_name,
                    pasta_materiais
                )


def baixar_atividades(classroom, drive, course_id, pasta):

    atividades = classroom.courses().courseWork().list(
        courseId=course_id
    ).execute().get("courseWork", [])

    pasta_atividades = os.path.join(pasta, "Atividades")

    os.makedirs(pasta_atividades, exist_ok=True)

    for atividade in atividades:

        titulo = atividade["title"]

        pasta_atividade = os.path.join(pasta_atividades, titulo)

        os.makedirs(pasta_atividade, exist_ok=True)

        if "materials" not in atividade:
            continue

        for item in atividade["materials"]:

            if "driveFile" in item:

                file_id = item["driveFile"]["driveFile"]["id"]

                file_name = item["driveFile"]["driveFile"]["title"]

                print("\nBaixando arquivo da atividade:", file_name)

                baixar_arquivo(
                    drive,
                    file_id,
                    file_name,
                    pasta_atividade
                )


def main():

    creds = autenticar()

    classroom = build("classroom", "v1", credentials=creds)

    drive = build("drive", "v3", credentials=creds)

    curso = escolher_curso(classroom)

    course_id = curso["id"]

    nome_curso = curso["name"]

    pasta = f"downloads/{nome_curso}"

    os.makedirs(pasta, exist_ok=True)

    print("\nBaixando materiais da turma...\n")

    baixar_materiais(classroom, drive, course_id, pasta)

    print("\nBaixando atividades...\n")

    baixar_atividades(classroom, drive, course_id, pasta)

    print("\nDOWNLOAD FINALIZADO")


if __name__ == "__main__":
    main()