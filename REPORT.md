# Звіт: Jenkins — базовий CI/CD-пайплайн (диспетчер, агент, сервер розгортання)

**Виконав:** Турковський Павло Михайлович, група 546а
**Репозиторій:** https://github.com/pmakin/nature-random

## 1. Завдання

Встановити і налаштувати Jenkins за прикладом навчального матеріалу та реалізувати базовий пайплайн з Jenkins-диспетчером (controller), агентом і сервером розгортання. Пайплайн автоматично забирає код з GitHub, встановлює залежності, запускає тести, пакує застосунок і розгортає його на окремому сервері.

## 2. Схема стенда

```
 GitHub (nature-random)
        │  git (pollSCM кожні ~2 хв)
        ▼
 VM1 jenkins-master 192.168.56.101 ── SSH (jenkins-agent) ──► VM2 jenkins-agent 192.168.56.102
   Jenkins LTS, UI :8080                                       label linux-python, Python 3, git
                                                                     │ scp + ssh (deploy-ssh)
                                                                     ▼
                                                     VM3 deploy-server 192.168.56.103
                                                       nginx :80 → gunicorn :8000 (systemd)
```

| ВМ | Роль | ОС | Мережа |
|---|---|---|---|
| VM1 | Jenkins-диспетчер | Ubuntu Server 24.04 LTS | NAT + Host-only 192.168.56.101 |
| VM2 | Jenkins-агент | Ubuntu Server 24.04 LTS | NAT + Host-only 192.168.56.102 |
| VM3 | Сервер розгортання | Ubuntu Server 24.04 LTS | NAT + Host-only 192.168.56.103 |

Диспетчер не виконує збірок (кількість executors = 0): уся робота йде на агенті, як і рекомендовано в лекції 3.

![Три віртуальні машини у VirtualBox](docs/screenshots/01-virtualbox.png)

## 3. Підготовка віртуальних машин

На кожній ВМ (адаптер 1 — NAT, адаптер 2 — Host-only):

```bash
sudo apt update && sudo apt -y upgrade
sudo hostnamectl set-hostname jenkins-master      # jenkins-agent / deploy-server
ip -br a                                          # перевірити адресу Host-only
```

Статична адреса Host-only — `/etc/netplan/60-hostonly.yaml` (інтерфейс `enp0s8`, адреса своя для кожної ВМ):

```yaml
network:
  version: 2
  ethernets:
    enp0s8:
      addresses: [192.168.56.101/24]
```

```bash
sudo chmod 600 /etc/netplan/60-hostonly.yaml && sudo netplan apply
```

![Адреси ВМ (ip -br a)](docs/screenshots/02-ip.png)

## 4. VM1 — встановлення Jenkins

```bash
sudo apt install -y fontconfig openjdk-21-jre
sudo wget -O /etc/apt/keyrings/jenkins-keyring.asc \
  https://pkg.jenkins.io/debian-stable/jenkins.io-2026.key
echo "deb [signed-by=/etc/apt/keyrings/jenkins-keyring.asc] https://pkg.jenkins.io/debian-stable binary/" \
  | sudo tee /etc/apt/sources.list.d/jenkins.list > /dev/null
sudo apt update && sudo apt install -y jenkins
sudo systemctl enable --now jenkins
systemctl status jenkins --no-pager
sudo cat /var/lib/jenkins/secrets/initialAdminPassword
```

У браузері: `http://192.168.56.101:8080` → вставити пароль → **Install suggested plugins** → створити адміністратора → Jenkins URL `http://192.168.56.101:8080/`.

Додаткові плагіни (**Manage Jenkins → Plugins → Available**): **SSH Build Agents**, **SSH Agent**, **Pipeline: Stage View**, **JUnit** (якщо не встановлено). Git і Pipeline вже входять до suggested.

![Jenkins запущено (systemctl status)](docs/screenshots/03-jenkins-status.png)

![Unlock Jenkins](docs/screenshots/04-unlock.png)

![Встановлені плагіни SSH Build Agents та SSH Agent](docs/screenshots/05-plugins.png)

## 5. VM2 — агент

На агенті потрібні Java (для процесу агента), git і Python:

```bash
sudo apt install -y openjdk-21-jre-headless git python3 python3-venv curl openssh-client
sudo useradd -m -s /bin/bash jenkins
sudo mkdir -p /home/jenkins/agent && sudo chown jenkins:jenkins /home/jenkins/agent
```

Ключ для підключення диспетчера до агента (створюється на VM1 від користувача jenkins):

```bash
# VM1
sudo -u jenkins ssh-keygen -t ed25519 -N "" -f /var/lib/jenkins/.ssh/agent_key
sudo cat /var/lib/jenkins/.ssh/agent_key.pub
# VM2 — додати відкритий ключ
sudo -u jenkins mkdir -p /home/jenkins/.ssh
echo "<вміст agent_key.pub>" | sudo -u jenkins tee -a /home/jenkins/.ssh/authorized_keys
sudo chmod 700 /home/jenkins/.ssh && sudo chmod 600 /home/jenkins/.ssh/authorized_keys
```

**Credentials** (Manage Jenkins → Credentials → System → Global → Add): тип *SSH Username with private key*, ID `agent-ssh`, username `jenkins`, private key — вміст `/var/lib/jenkins/.ssh/agent_key`.

**Вузол** (Manage Jenkins → Nodes → New Node): ім'я `agent-1`, *Permanent Agent*; Number of executors `2`; Remote root directory `/home/jenkins/agent`; Labels `linux-python` (без пробілів після назви); Usage *Only build jobs with label expressions matching this node*; Launch method *Launch agents via SSH*, Host `192.168.56.102`, Credentials `agent-ssh`, Host Key Verification Strategy *Manually trusted key*.

На вузлі **Built-In Node** встановити Number of executors = `0`.

![Налаштування вузла agent-1](docs/screenshots/06-node-config.png)

![Агент підключено (Nodes — agent-1 online)](docs/screenshots/07-node-online.png)

## 6. VM3 — сервер розгортання

```bash
sudo apt install -y python3 python3-venv nginx curl
sudo useradd -m -s /bin/bash deploy
sudo mkdir -p /opt/nature-random/{incoming,releases}
sudo chown -R deploy:deploy /opt/nature-random
```

Файли з каталогу `config/` репозиторію:

```bash
sudo cp config/nature-random.service /etc/systemd/system/
sudo cp config/nginx.conf /etc/nginx/sites-available/nature-random
sudo ln -sf /etc/nginx/sites-available/nature-random /etc/nginx/sites-enabled/nature-random
sudo rm -f /etc/nginx/sites-enabled/default
sudo cp config/sudoers-deploy /etc/sudoers.d/deploy && sudo chmod 440 /etc/sudoers.d/deploy
sudo visudo -c
sudo systemctl daemon-reload && sudo systemctl enable nature-random
sudo nginx -t && sudo systemctl reload nginx
```

Ключ розгортання — генерується на агенті, відкрита частина додається користувачу deploy на VM3:

```bash
# VM2
sudo -u jenkins ssh-keygen -t ed25519 -N "" -f /home/jenkins/.ssh/deploy_key
sudo cat /home/jenkins/.ssh/deploy_key.pub
# VM3
sudo -u deploy mkdir -p /home/deploy/.ssh
echo "<вміст deploy_key.pub>" | sudo -u deploy tee -a /home/deploy/.ssh/authorized_keys
sudo chmod 700 /home/deploy/.ssh && sudo chmod 600 /home/deploy/.ssh/authorized_keys
# VM2 — перевірка і запис ключа хоста
sudo -u jenkins ssh -i /home/jenkins/.ssh/deploy_key deploy@192.168.56.103 hostname
```

**Credentials:** *SSH Username with private key*, ID `deploy-ssh`, username `deploy`, private key — вміст `deploy_key`.

![Credentials agent-ssh і deploy-ssh](docs/screenshots/08-credentials.png)

![Налаштування сервера розгортання (nginx -t, systemctl)](docs/screenshots/09-deploy-server.png)

## 7. Пайплайн

`Jenkinsfile` у корені репозиторію (Pipeline as code):

| Етап | Що робить |
|---|---|
| Checkout | очищує workspace і клонує репозиторій |
| Dependencies | створює venv і ставить `requirements-dev.txt` |
| Tests | `pytest` з JUnit-звітом (публікується в Jenkins) |
| Package | архів `dist/nature-random.tar.gz`, зберігається як артефакт |
| Deploy | `scp` архіву і запуск `scripts/deploy.sh` на VM3 через `sshagent(['deploy-ssh'])` |
| Smoke test | `curl` на `/health` і `/` сервера розгортання |

`scripts/deploy.sh` розпаковує реліз у `/opt/nature-random/releases/<номер збірки>`, створює venv, атомарно перемикає симлінк `current`, перезапускає сервіс і перевіряє `/health`; якщо перевірка не пройшла — повертає попередній реліз (стратегія *recreate* з відкатом).

**Створення завдання:** New Item → `nature-random` → *Pipeline* → Pipeline: *Pipeline script from SCM*, SCM *Git*, Repository URL `https://github.com/pmakin/nature-random.git`, Branch `*/main`, Script Path `Jenkinsfile` → Save → **Build Now** (перший запуск вручну, далі — pollSCM).

![Налаштування Pipeline from SCM](docs/screenshots/10-job-config.png)

![Stage View — усі етапи успішні](docs/screenshots/11-stage-view.png)

![Console Output: збірка на agent-1, етап Deploy](docs/screenshots/12-console.png)

![Результати тестів (JUnit)](docs/screenshots/13-tests.png)

## 8. Перевірка

Застосунок доступний на сервері розгортання: `http://192.168.56.103/`.

![Застосунок на сервері розгортання](docs/screenshots/14-app.png)

Перевірка CI: змінено `VERSION` на `1.0.1` і зроблено `git push` — протягом ~2 хв Jenkins автоматично запустив нову збірку, і на сторінці з'явилася нова версія.

![Автоматична збірка після push (Started by an SCM change)](docs/screenshots/15-auto-build.png)

![Нова версія застосунку](docs/screenshots/16-new-version.png)

## 9. Висновки

Розгорнуто стенд CI/CD із трьох віртуальних машин: Jenkins-диспетчер керує збірками, але сам їх не виконує; агент з міткою `linux-python` підключається по SSH і виконує всі етапи пайплайну; сервер розгортання обслуговує застосунок через nginx і gunicorn під керуванням systemd. Пайплайн описано кодом у `Jenkinsfile`: він забирає код з GitHub, встановлює залежності, запускає тести з публікацією результатів, пакує артефакт, розгортає його по SSH з атомарним перемиканням релізу та відкатом у разі помилки і виконує smoke-тест. Після push у гілку `main` збірка запускається автоматично.
