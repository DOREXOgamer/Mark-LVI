"""
Builds skills/commands/*.json from the tables below.

    python skills/_build_commands.py

Each table row becomes one command skill: a name, the phrases that trigger it
(pt-BR), and steps that actions/skills.py runs with the assistant's existing
abilities. Edit a table and run this again; the JSON is what the app reads.

Step kinds:  app | url | uri | keys | press | volume | wait | close
A trigger may contain {q}: the rest of the sentence becomes the query.
"""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

OUT = Path(__file__).resolve().parent / "commands"


def slug(text: str) -> str:
    t = unicodedata.normalize("NFKD", text.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", t).strip("_")


# ── apps: opened and closed by name through open_app / computer_control ──────
APPS = """
Google Chrome;Firefox;Microsoft Edge;Opera;Opera GX;Brave;Vivaldi;Tor Browser
Spotify;Deezer;Apple Music;Amazon Music;Tidal;VLC;Windows Media Player;Foobar2000;Audacity;AIMP;iTunes
Discord;Slack;Microsoft Teams;Zoom;Skype;Telegram;WhatsApp;Signal;Messenger;Element
Word;Excel;PowerPoint;Outlook;OneNote;Access;Publisher;OneDrive;LibreOffice Writer;LibreOffice Calc;LibreOffice Impress
Notion;Obsidian;Evernote;Todoist;Trello;Microsoft To Do;Joplin;Logseq;Anki;Xmind
Visual Studio Code;Visual Studio;PyCharm;IntelliJ IDEA;WebStorm;Android Studio;Sublime Text;Notepad++;Atom;Cursor
Git Bash;GitHub Desktop;Docker Desktop;Postman;Insomnia;DBeaver;MySQL Workbench;pgAdmin;MongoDB Compass;Windows Terminal
PowerShell;Prompt de Comando;WSL;Ubuntu;FileZilla;PuTTY;WinSCP;VirtualBox;VMware Workstation;Hyper-V Manager
Blender;Unity Hub;Unreal Engine;Godot;GIMP;Inkscape;Krita;Paint.NET;Photoshop;Illustrator
Premiere Pro;After Effects;Lightroom;DaVinci Resolve;Shotcut;Kdenlive;OBS Studio;Streamlabs;Camtasia;CapCut
Figma;Canva;Affinity Photo;Affinity Designer;SketchUp;AutoCAD;Fusion 360;FreeCAD;Cura;PrusaSlicer
Steam;Epic Games Launcher;GOG Galaxy;Battle.net;EA App;Ubisoft Connect;Xbox;Riot Client;Minecraft Launcher;Roblox
Bloco de Notas;Calculadora;Paint;Paint 3D;Ferramenta de Captura;Explorador de Arquivos;Painel de Controle;Gerenciador de Tarefas;Configurações;Microsoft Store
Relógio;Calendário;Mapas;Fotos;Câmera;Gravador de Voz;Clima;Notícias;Dicas;Xbox Game Bar
Editor do Registro;Gerenciador de Dispositivos;Gerenciamento de Disco;Visualizador de Eventos;Monitor de Recursos;Informações do Sistema;Serviços;Agendador de Tarefas;Limpeza de Disco;Desfragmentador
Lupa;Teclado Virtual;Narrador;Mapa de Caracteres;Conexão de Área de Trabalho Remota;Assistência Rápida;Windows Security;Firewall do Windows;Backup;Restauração do Sistema
7-Zip;WinRAR;qBittorrent;uTorrent;IDM;Free Download Manager;Bitwarden;KeePass;1Password;NordVPN
ProtonVPN;Malwarebytes;CCleaner;CPU-Z;GPU-Z;HWMonitor;MSI Afterburner;CrystalDiskInfo;Rufus;Ventoy
AnyDesk;TeamViewer;Parsec;Moonlight;Sunshine;ShareX;Lightshot;Greenshot;Everything;PowerToys
Adobe Acrobat;Foxit Reader;SumatraPDF;Calibre;Kindle;Audible;Netflix;Prime Video;Disney Plus;Plex
Kodi;Stremio;HBO Max;Globoplay;Crunchyroll;Twitch;YouTube Music;Spotify Podcasts;Pocket Casts;Deezer Podcasts
Locally Uncensored;LM Studio;Ollama;Jan;ChatGPT;Claude;Copilot;Perplexity;Gemini;Poe
"""

# ── sites: name | url ────────────────────────────────────────────────────────
SITES = """
Unity Manual|https://docs.unity3d.com/Manual/index.html;Unity Scripting API|https://docs.unity3d.com/ScriptReference/index.html;Unity Learn|https://learn.unity.com;Unity Discussions|https://discussions.unity.com;Unity Dashboard|https://cloud.unity.com
YouTube|https://www.youtube.com;Gmail|https://mail.google.com;Google|https://www.google.com;Google Drive|https://drive.google.com;Google Docs|https://docs.google.com
Google Planilhas|https://sheets.google.com;Google Slides|https://slides.google.com;Google Agenda|https://calendar.google.com;Google Maps|https://maps.google.com;Google Fotos|https://photos.google.com
Google Tradutor|https://translate.google.com;Google Keep|https://keep.google.com;Google Meet|https://meet.google.com;Google Notícias|https://news.google.com;Google Earth|https://earth.google.com/web
Google Classroom|https://classroom.google.com;Google Forms|https://forms.google.com;Google Analytics|https://analytics.google.com;Google Play|https://play.google.com;Google Scholar|https://scholar.google.com
Outlook Web|https://outlook.live.com;OneDrive Web|https://onedrive.live.com;Office Online|https://www.office.com;Microsoft 365|https://www.microsoft365.com;Bing|https://www.bing.com
Facebook|https://www.facebook.com;Instagram|https://www.instagram.com;X Twitter|https://x.com;TikTok|https://www.tiktok.com;LinkedIn|https://www.linkedin.com
Reddit|https://www.reddit.com;Pinterest|https://www.pinterest.com;Tumblr|https://www.tumblr.com;Threads|https://www.threads.net;Bluesky|https://bsky.app
WhatsApp Web|https://web.whatsapp.com;Telegram Web|https://web.telegram.org;Discord Web|https://discord.com/app;Messenger Web|https://www.messenger.com;Snapchat Web|https://web.snapchat.com
Netflix|https://www.netflix.com;Prime Video|https://www.primevideo.com;Disney Plus|https://www.disneyplus.com;Max|https://www.max.com;Globoplay|https://globoplay.globo.com
Crunchyroll|https://www.crunchyroll.com;Twitch|https://www.twitch.tv;Kick|https://kick.com;Spotify Web|https://open.spotify.com;Deezer Web|https://www.deezer.com
YouTube Music|https://music.youtube.com;SoundCloud|https://soundcloud.com;Apple Music Web|https://music.apple.com;Letterboxd|https://letterboxd.com;IMDb|https://www.imdb.com
Rotten Tomatoes|https://www.rottentomatoes.com;JustWatch|https://www.justwatch.com/br;Filmow|https://filmow.com;MyAnimeList|https://myanimelist.net;Goodreads|https://www.goodreads.com
G1|https://g1.globo.com;UOL|https://www.uol.com.br;Folha de S.Paulo|https://www.folha.uol.com.br;Estadão|https://www.estadao.com.br;CNN Brasil|https://www.cnnbrasil.com.br
BBC Brasil|https://www.bbc.com/portuguese;O Globo|https://oglobo.globo.com;Terra|https://www.terra.com.br;R7|https://www.r7.com;Metrópoles|https://www.metropoles.com
ge Globo|https://ge.globo.com;ESPN Brasil|https://www.espn.com.br;Lance|https://www.lance.com.br;Placar|https://placar.com.br;Sofascore|https://www.sofascore.com
Valor Econômico|https://valor.globo.com;InfoMoney|https://www.infomoney.com.br;Exame|https://exame.com;Investing|https://br.investing.com;TradingView|https://www.tradingview.com
Tecmundo|https://www.tecmundo.com.br;Olhar Digital|https://olhardigital.com.br;Canaltech|https://canaltech.com.br;Tecnoblog|https://tecnoblog.net;The Verge|https://www.theverge.com
Ars Technica|https://arstechnica.com;Hacker News|https://news.ycombinator.com;TechCrunch|https://techcrunch.com;Wired|https://www.wired.com;Engadget|https://www.engadget.com
Amazon|https://www.amazon.com.br;Mercado Livre|https://www.mercadolivre.com.br;Shopee|https://shopee.com.br;AliExpress|https://pt.aliexpress.com;Magazine Luiza|https://www.magazineluiza.com.br
Americanas|https://www.americanas.com.br;Casas Bahia|https://www.casasbahia.com.br;Kabum|https://www.kabum.com.br;Pichau|https://www.pichau.com.br;Terabyte|https://www.terabyteshop.com.br
OLX|https://www.olx.com.br;Enjoei|https://www.enjoei.com.br;Shein|https://br.shein.com;Netshoes|https://www.netshoes.com.br;Zoom Comparador|https://www.zoom.com.br
Buscapé|https://www.buscape.com.br;Pelando|https://www.pelando.com.br;iFood|https://www.ifood.com.br;Rappi|https://www.rappi.com.br;Uber|https://www.uber.com/br/pt-br/
99|https://99app.com;Booking|https://www.booking.com;Airbnb|https://www.airbnb.com.br;Decolar|https://www.decolar.com;Google Voos|https://www.google.com/travel/flights
Skyscanner|https://www.skyscanner.com.br;LATAM|https://www.latamairlines.com/br/pt;GOL|https://www.voegol.com.br;Azul|https://www.voeazul.com.br;Trivago|https://www.trivago.com.br
GitHub|https://github.com;GitLab|https://gitlab.com;Stack Overflow|https://stackoverflow.com;MDN|https://developer.mozilla.org;W3Schools|https://www.w3schools.com
Python Docs|https://docs.python.org/3;PyPI|https://pypi.org;npm|https://www.npmjs.com;React Docs|https://react.dev;Vue Docs|https://vuejs.org
Angular Docs|https://angular.dev;Svelte Docs|https://svelte.dev;Next.js Docs|https://nextjs.org/docs;Node.js Docs|https://nodejs.org/docs;Deno|https://deno.com
TypeScript Docs|https://www.typescriptlang.org/docs;Rust Docs|https://doc.rust-lang.org;Go Docs|https://go.dev/doc;Kotlin Docs|https://kotlinlang.org/docs;Java Docs|https://docs.oracle.com/en/java
C Sharp Docs|https://learn.microsoft.com/dotnet/csharp;Microsoft Learn|https://learn.microsoft.com;Docker Hub|https://hub.docker.com;Kubernetes Docs|https://kubernetes.io/docs;Terraform Docs|https://developer.hashicorp.com/terraform/docs
AWS Console|https://console.aws.amazon.com;Google Cloud Console|https://console.cloud.google.com;Azure Portal|https://portal.azure.com;Vercel|https://vercel.com;Netlify|https://app.netlify.com
Cloudflare|https://dash.cloudflare.com;Supabase|https://supabase.com/dashboard;Firebase|https://console.firebase.google.com;Heroku|https://dashboard.heroku.com;Render|https://dashboard.render.com
Replit|https://replit.com;CodePen|https://codepen.io;CodeSandbox|https://codesandbox.io;JSFiddle|https://jsfiddle.net;LeetCode|https://leetcode.com
HackerRank|https://www.hackerrank.com;Codewars|https://www.codewars.com;Kaggle|https://www.kaggle.com;Hugging Face|https://huggingface.co;Papers with Code|https://paperswithcode.com
arXiv|https://arxiv.org;Google AI Studio|https://aistudio.google.com;ChatGPT Web|https://chatgpt.com;Claude Web|https://claude.ai;Perplexity Web|https://www.perplexity.ai
Gemini Web|https://gemini.google.com;Copilot Web|https://copilot.microsoft.com;DeepSeek Web|https://chat.deepseek.com;Poe Web|https://poe.com;Midjourney|https://www.midjourney.com
Regex101|https://regex101.com;JSON Formatter|https://jsonformatter.org;Can I Use|https://caniuse.com;DevDocs|https://devdocs.io;Excalidraw|https://excalidraw.com
draw.io|https://app.diagrams.net;Miro|https://miro.com/app;Figma Web|https://www.figma.com;Canva Web|https://www.canva.com;Photopea|https://www.photopea.com
Remove.bg|https://www.remove.bg;TinyPNG|https://tinypng.com;Unsplash|https://unsplash.com;Pexels|https://www.pexels.com;Freepik|https://www.freepik.com
Flaticon|https://www.flaticon.com;Google Fonts|https://fonts.google.com;Coolors|https://coolors.co;Dribbble|https://dribbble.com;Behance|https://www.behance.net
Sketchfab|https://sketchfab.com;Poly Haven|https://polyhaven.com;Thingiverse|https://www.thingiverse.com;Printables|https://www.printables.com;Mixamo|https://www.mixamo.com
Blender Manual|https://docs.blender.org/manual/pt;Blender Python API|https://docs.blender.org/api/current;BlenderKit|https://www.blenderkit.com;Itch.io|https://itch.io;Unity Asset Store|https://assetstore.unity.com
Steam Web|https://store.steampowered.com;Epic Games Store|https://store.epicgames.com;GOG|https://www.gog.com;Humble Bundle|https://www.humblebundle.com;IsThereAnyDeal|https://isthereanydeal.com
SteamDB|https://steamdb.info;HowLongToBeat|https://howlongtobeat.com;Nexus Mods|https://www.nexusmods.com;ProtonDB|https://www.protondb.com;Metacritic|https://www.metacritic.com
Wikipedia|https://pt.wikipedia.org;Wikipedia em Inglês|https://en.wikipedia.org;Dicionário Michaelis|https://michaelis.uol.com.br;Dicio|https://www.dicio.com.br;Sinônimos|https://www.sinonimos.com.br
Conjugação|https://www.conjugacao.com.br;Linguee|https://www.linguee.com.br;DeepL|https://www.deepl.com/translator;Reverso|https://context.reverso.net;Duolingo|https://www.duolingo.com
Khan Academy|https://pt.khanacademy.org;Coursera|https://www.coursera.org;Udemy|https://www.udemy.com;edX|https://www.edx.org;Alura|https://www.alura.com.br
Rocketseat|https://www.rocketseat.com.br;freeCodeCamp|https://www.freecodecamp.org;Brilliant|https://brilliant.org;Wolfram Alpha|https://www.wolframalpha.com;Desmos|https://www.desmos.com/calculator
GeoGebra|https://www.geogebra.org/calculator;Symbolab|https://www.symbolab.com;Brainly|https://brainly.com.br;Toda Matéria|https://www.todamateria.com.br;Brasil Escola|https://brasilescola.uol.com.br
gov.br|https://www.gov.br;Receita Federal|https://www.gov.br/receitafederal;INSS Meu|https://meu.inss.gov.br;Detran SP|https://www.detran.sp.gov.br;ENEM|https://enem.inep.gov.br
Correios Rastreio|https://rastreamento.correios.com.br;Banco Central|https://www.bcb.gov.br;Registrato|https://www.bcb.gov.br/cidadaniafinanceira/registrato;Serasa|https://www.serasa.com.br;Nubank|https://nubank.com.br
Inter|https://www.bancointer.com.br;Itaú|https://www.itau.com.br;Bradesco|https://banco.bradesco;Caixa|https://www.caixa.gov.br;Banco do Brasil|https://www.bb.com.br
PicPay|https://www.picpay.com;Mercado Pago|https://www.mercadopago.com.br;PayPal|https://www.paypal.com;Wise|https://wise.com;Binance|https://www.binance.com
Clima Tempo|https://www.climatempo.com.br;Windy|https://www.windy.com;Previsão INMET|https://portal.inmet.gov.br;Speedtest|https://www.speedtest.net;Fast|https://fast.com
Down Detector|https://downdetector.com.br;Have I Been Pwned|https://haveibeenpwned.com;VirusTotal|https://www.virustotal.com;Meu IP|https://www.whatismyip.com;Time and Date|https://www.timeanddate.com
Letras|https://www.letras.mus.br;Cifra Club|https://www.cifraclub.com.br;Genius|https://genius.com;Shazam Web|https://www.shazam.com;Last.fm|https://www.last.fm
TudoGostoso|https://www.tudogostoso.com.br;Panelinha|https://panelinha.com.br;Receitas Nestlé|https://www.receitasnestle.com.br;Tabela TACO|https://www.tbca.net.br;MyFitnessPal|https://www.myfitnesspal.com
Strava|https://www.strava.com;Calculadora IMC|https://www.calculoimc.com.br;Hevy|https://www.hevyapp.com;Medium|https://medium.com;Substack|https://substack.com
Dev.to|https://dev.to;Product Hunt|https://www.producthunt.com;Indie Hackers|https://www.indiehackers.com;Quora|https://www.quora.com;Archive.org|https://archive.org
"""

# ── searches: name | url template with {q} | trigger verbs ────────────────────
SEARCHES = """
Unity Docs|https://docs.unity3d.com/ScriptReference/30_search.html?q={q};Unity Manual|https://docs.unity3d.com/Manual/30_search.html?q={q};Unity Asset Store|https://assetstore.unity.com/?q={q};Unity Discussions|https://discussions.unity.com/search?q={q};Unity Learn|https://learn.unity.com/search?k=[%22q:{q}%22]
Google|https://www.google.com/search?q={q};YouTube|https://www.youtube.com/results?search_query={q};Wikipedia|https://pt.wikipedia.org/w/index.php?search={q};Google Imagens|https://www.google.com/search?tbm=isch&q={q};Google Notícias|https://news.google.com/search?q={q}&hl=pt-BR
Google Maps|https://www.google.com/maps/search/{q};Bing|https://www.bing.com/search?q={q};DuckDuckGo|https://duckduckgo.com/?q={q};Amazon|https://www.amazon.com.br/s?k={q};Mercado Livre|https://lista.mercadolivre.com.br/{q}
Shopee|https://shopee.com.br/search?keyword={q};AliExpress|https://pt.aliexpress.com/w/wholesale-{q}.html;Kabum|https://www.kabum.com.br/busca/{q};Magazine Luiza|https://www.magazineluiza.com.br/busca/{q};Zoom|https://www.zoom.com.br/search?q={q}
Buscapé|https://www.buscape.com.br/search?q={q};OLX|https://www.olx.com.br/brasil?q={q};GitHub|https://github.com/search?q={q};Stack Overflow|https://stackoverflow.com/search?q={q};MDN|https://developer.mozilla.org/pt-BR/search?q={q}
PyPI|https://pypi.org/search/?q={q};npm|https://www.npmjs.com/search?q={q};Docker Hub|https://hub.docker.com/search?q={q};Hugging Face|https://huggingface.co/search/full-text?q={q};arXiv|https://arxiv.org/search/?query={q}&searchtype=all
Google Scholar|https://scholar.google.com/scholar?q={q};Reddit|https://www.reddit.com/search/?q={q};X Twitter|https://x.com/search?q={q};TikTok|https://www.tiktok.com/search?q={q};Instagram|https://www.instagram.com/explore/search/keyword/?q={q}
LinkedIn|https://www.linkedin.com/search/results/all/?keywords={q};Pinterest|https://br.pinterest.com/search/pins/?q={q};Spotify|https://open.spotify.com/search/{q};YouTube Music|https://music.youtube.com/search?q={q};SoundCloud|https://soundcloud.com/search?q={q}
Letras|https://www.letras.mus.br/?q={q};Cifra Club|https://www.cifraclub.com.br/?q={q};Genius|https://genius.com/search?q={q};IMDb|https://www.imdb.com/find/?q={q};JustWatch|https://www.justwatch.com/br/busca?q={q}
Netflix|https://www.netflix.com/search?q={q};Twitch|https://www.twitch.tv/search?term={q};Steam|https://store.steampowered.com/search/?term={q};SteamDB|https://steamdb.info/search/?a=all&q={q};Nexus Mods|https://www.nexusmods.com/search/?gsearch={q}
Sketchfab|https://sketchfab.com/search?q={q};Thingiverse|https://www.thingiverse.com/search?q={q};Printables|https://www.printables.com/search/models?q={q};Unsplash|https://unsplash.com/s/photos/{q};Pexels|https://www.pexels.com/search/{q}
Freepik|https://www.freepik.com/search?query={q};Flaticon|https://www.flaticon.com/search?word={q};Google Fonts|https://fonts.google.com/?query={q};Dicio|https://www.dicio.com.br/pesquisa.php?q={q};Sinônimos|https://www.sinonimos.com.br/busca.php?q={q}
Google Tradutor|https://translate.google.com/?sl=auto&tl=pt&text={q};DeepL|https://www.deepl.com/translator#auto/pt/{q};Linguee|https://www.linguee.com.br/portugues-ingles/search?query={q};Wolfram Alpha|https://www.wolframalpha.com/input?i={q};TudoGostoso|https://www.tudogostoso.com.br/busca?q={q}
Correios|https://rastreamento.correios.com.br/app/index.php?objeto={q};Booking|https://www.booking.com/searchresults.pt-br.html?ss={q};Airbnb|https://www.airbnb.com.br/s/{q}/homes;Google Voos|https://www.google.com/travel/flights?q={q};Archive.org|https://archive.org/search?query={q}
Perplexity|https://www.perplexity.ai/search?q={q};ChatGPT|https://chatgpt.com/?q={q};Blender Manual|https://docs.blender.org/manual/pt/latest/search.html?q={q};Python Docs|https://docs.python.org/3/search.html?q={q};Microsoft Learn|https://learn.microsoft.com/pt-br/search/?terms={q}
"""

# ── Windows settings pages: name | ms-settings URI ───────────────────────────
SETTINGS = """
Configurações|ms-settings:;Tela|ms-settings:display;Som|ms-settings:sound;Dispositivos de som|ms-settings:sound-devices;Volume por aplicativo|ms-settings:apps-volume
Notificações|ms-settings:notifications;Foco|ms-settings:quiethours;Energia e bateria|ms-settings:powersleep;Bateria|ms-settings:batterysaver;Armazenamento|ms-settings:storagesense
Multitarefa|ms-settings:multitasking;Área de transferência|ms-settings:clipboard;Área de trabalho remota|ms-settings:remotedesktop;Sobre o computador|ms-settings:about;Ativação do Windows|ms-settings:activation
Solução de problemas|ms-settings:troubleshoot;Recuperação|ms-settings:recovery;Projetar nesta tela|ms-settings:project;Bluetooth|ms-settings:bluetooth;Impressoras|ms-settings:printers
Mouse|ms-settings:mousetouchpad;Touchpad|ms-settings:devices-touchpad;Caneta e Windows Ink|ms-settings:pen;Reprodução automática|ms-settings:autoplay;USB|ms-settings:usb
Câmeras|ms-settings:camera;Wi-Fi|ms-settings:network-wifi;Ethernet|ms-settings:network-ethernet;Status da rede|ms-settings:network-status;VPN|ms-settings:network-vpn
Modo avião|ms-settings:network-airplanemode;Hotspot móvel|ms-settings:network-mobilehotspot;Proxy|ms-settings:network-proxy;Uso de dados|ms-settings:datausage;Configurações avançadas de rede|ms-settings:network-advancedsettings
Personalização|ms-settings:personalization;Plano de fundo|ms-settings:personalization-background;Cores|ms-settings:colors;Temas|ms-settings:themes;Tela de bloqueio|ms-settings:lockscreen
Iniciar|ms-settings:personalization-start;Barra de tarefas|ms-settings:taskbar;Fontes|ms-settings:fonts;Teclado virtual|ms-settings:personalization-touchkeyboard;Aplicativos instalados|ms-settings:appsfeatures
Aplicativos padrão|ms-settings:defaultapps;Aplicativos de inicialização|ms-settings:startupapps;Recursos opcionais|ms-settings:optionalfeatures;Mapas offline|ms-settings:maps;Reprodução de vídeo|ms-settings:videoplayback
Contas|ms-settings:accounts;Suas informações|ms-settings:yourinfo;Email e contas|ms-settings:emailandaccounts;Opções de entrada|ms-settings:signinoptions;Windows Hello|ms-settings:signinoptions-launchfaceenrollment
Família e outros usuários|ms-settings:otherusers;Backup do Windows|ms-settings:backup;Data e hora|ms-settings:dateandtime;Região|ms-settings:regionformatting;Idioma|ms-settings:regionlanguage
Digitação|ms-settings:typing;Fala|ms-settings:speech;Jogos|ms-settings:gaming-gamebar;Capturas de jogos|ms-settings:gaming-gamedvr;Modo de jogo|ms-settings:gaming-gamemode
Acessibilidade|ms-settings:easeofaccess;Tamanho do texto|ms-settings:easeofaccess-display;Ponteiro do mouse|ms-settings:easeofaccess-mousepointer;Lupa nas configurações|ms-settings:easeofaccess-magnifier;Alto contraste|ms-settings:easeofaccess-highcontrast
Narrador nas configurações|ms-settings:easeofaccess-narrator;Legendas|ms-settings:easeofaccess-closedcaptioning;Filtros de cor|ms-settings:easeofaccess-colorfilter;Teclado acessível|ms-settings:easeofaccess-keyboard;Controle por voz|ms-settings:easeofaccess-speechrecognition
Privacidade|ms-settings:privacy;Permissão de localização|ms-settings:privacy-location;Permissão de câmera|ms-settings:privacy-webcam;Permissão de microfone|ms-settings:privacy-microphone;Permissão de notificações|ms-settings:privacy-notifications
Histórico de atividades|ms-settings:privacy-activityhistory;Diagnóstico e comentários|ms-settings:privacy-feedback;Permissão de contatos|ms-settings:privacy-contacts;Permissão de calendário|ms-settings:privacy-calendar;Permissão de arquivos|ms-settings:privacy-documents
Windows Update|ms-settings:windowsupdate;Histórico de atualizações|ms-settings:windowsupdate-history;Opções avançadas de atualização|ms-settings:windowsupdate-options;Windows Insider|ms-settings:windowsinsider;Segurança do Windows|ms-settings:windowsdefender
Para desenvolvedores|ms-settings:developers;Localizar meu dispositivo|ms-settings:findmydevice;Luz noturna|ms-settings:nightlight;Gráficos|ms-settings:display-advancedgraphics;HDR|ms-settings:display-hdr
"""

# ── keyboard shortcuts: name | keys | extra trigger ──────────────────────────
SHORTCUTS = """
Play no Unity|ctrl+p;Pausar no Unity|ctrl+shift+p;Avançar um frame no Unity|ctrl+alt+p;Ferramenta mover no Unity|w;Ferramenta girar no Unity|e;Ferramenta escalar no Unity|r;Ferramenta retângulo no Unity|t;Ferramenta mão no Unity|q;Focar objeto no Unity|f;Duplicar no Unity|ctrl+d
Alinhar com a vista no Unity|ctrl+shift+f;Build Profiles do Unity|ctrl+shift+b;Salvar cena no Unity|ctrl+s;Console do Unity|ctrl+shift+c;Novo GameObject vazio no Unity|ctrl+shift+n;Renomear no Unity|f2;Ativar ou desativar objeto no Unity|alt+shift+a;Mover para a vista no Unity|ctrl+alt+f;Janela Scene do Unity|ctrl+1;Janela Game do Unity|ctrl+2
Janela Inspector do Unity|ctrl+3;Janela Hierarchy do Unity|ctrl+4;Janela Project do Unity|ctrl+5;Janela Animation do Unity|ctrl+6;Profiler do Unity|ctrl+7
Copiar|ctrl+c;Colar|ctrl+v;Recortar|ctrl+x;Desfazer|ctrl+z;Refazer|ctrl+y;Selecionar tudo|ctrl+a;Salvar|ctrl+s;Salvar como|ctrl+shift+s;Imprimir|ctrl+p;Abrir arquivo|ctrl+o
Novo arquivo|ctrl+n;Localizar|ctrl+f;Substituir|ctrl+h;Negrito|ctrl+b;Itálico|ctrl+i;Sublinhado|ctrl+u;Aumentar fonte|ctrl+shift+.;Diminuir fonte|ctrl+shift+,;Centralizar texto|ctrl+e;Alinhar à esquerda|ctrl+l
Alinhar à direita|ctrl+r;Justificar|ctrl+j;Nova aba|ctrl+t;Fechar aba|ctrl+w;Reabrir aba fechada|ctrl+shift+t;Próxima aba|ctrl+tab;Aba anterior|ctrl+shift+tab;Nova janela|ctrl+n;Janela anônima|ctrl+shift+n;Atualizar página|f5
Forçar atualização|ctrl+f5;Barra de endereço|ctrl+l;Favoritar página|ctrl+d;Histórico do navegador|ctrl+h;Downloads do navegador|ctrl+j;Ferramentas de desenvolvedor|f12;Zoom mais|ctrl+=;Zoom menos|ctrl+-;Zoom normal|ctrl+0;Tela cheia|f11
Voltar página|alt+left;Avançar página|alt+right;Página inicial do navegador|alt+home;Fechar janela|alt+f4;Trocar de janela|alt+tab;Minimizar tudo|win+m;Mostrar área de trabalho|win+d;Bloquear computador|win+l;Explorador|win+e;Executar|win+r
Configurações do Windows|win+i;Central de ações|win+a;Notificações do Windows|win+n;Pesquisa do Windows|win+s;Captura de tela recortada|win+shift+s;Print da tela inteira|win+printscreen;Gravação de tela|win+alt+r;Game Bar|win+g;Emojis|win+.;Histórico da área de transferência|win+v
Ditado do Windows|win+h;Projetar tela|win+p;Conectar dispositivos|win+k;Menu de link rápido|win+x;Visão de tarefas|win+tab;Nova área de trabalho virtual|win+ctrl+d;Fechar área de trabalho virtual|win+ctrl+f4;Próxima área de trabalho|win+ctrl+right;Área de trabalho anterior|win+ctrl+left;Lupa ligar|win+=
Lupa desligar|win+esc;Narrador ligar|win+ctrl+enter;Teclado virtual atalho|win+ctrl+o;Janela à esquerda|win+left;Janela à direita|win+right;Maximizar janela|win+up;Minimizar janela|win+down;Mover janela para outro monitor|win+shift+right;Layouts de janela|win+z;Widgets|win+w
Gerenciador de tarefas atalho|ctrl+shift+esc;Renomear|f2;Propriedades do arquivo|alt+enter;Nova pasta|ctrl+shift+n;Excluir|delete;Excluir permanentemente|shift+delete;Pasta acima|alt+up;Mostrar menu|alt;Menu de contexto|shift+f10;Ajuda|f1
Comentar linha no código|ctrl+/;Paleta de comandos|ctrl+shift+p;Abrir arquivo rápido|ctrl+p;Terminal do VS Code|ctrl+`;Formatar documento|shift+alt+f;Duplicar linha|shift+alt+down;Mover linha para cima|alt+up;Mover linha para baixo|alt+down;Ir para linha|ctrl+g;Multicursor|ctrl+alt+down
Pausar vídeo do YouTube|k;Avançar 10 segundos|l;Voltar 10 segundos|j;Mudo no YouTube|m;Legendas do YouTube|c;Tela cheia do YouTube|f;Modo cinema|t;Próximo vídeo|shift+n;Vídeo mais rápido|shift+.;Vídeo mais lento|shift+,
Mudo no Meet|ctrl+d;Câmera no Meet|ctrl+e;Mudo no Zoom|alt+a;Câmera no Zoom|alt+v;Compartilhar tela no Zoom|alt+s;Mudo no Teams|ctrl+shift+m;Câmera no Teams|ctrl+shift+o;Mudo no Discord|ctrl+shift+m;Ensurdecer no Discord|ctrl+shift+d;Levantar a mão no Teams|ctrl+shift+k
"""

# ── folders: name | shell: URI ───────────────────────────────────────────────
FOLDERS = """
Downloads|shell:Downloads;Documentos|shell:Personal;Imagens|shell:My Pictures;Músicas|shell:My Music;Vídeos|shell:My Video;Área de trabalho|shell:Desktop;Pasta do usuário|shell:Profile;Lixeira|shell:RecycleBinFolder;Este computador|shell:MyComputerFolder;Rede|shell:NetworkPlacesFolder
Capturas de tela|shell:Screenshots;Rolo da câmera|shell:Camera Roll;Favoritos|shell:Favorites;Fontes instaladas|shell:Fonts;Inicialização|shell:Startup;Menu Iniciar|shell:Start Menu;Programas|shell:Programs;AppData|shell:AppData;AppData Local|shell:Local AppData;Arquivos temporários|shell:Cache
Arquivos de programas|shell:ProgramFiles;Windows|shell:Windows;System32|shell:System;Recentes|shell:Recent;Enviar para|shell:SendTo;Modelos|shell:Templates;Jogos salvos|shell:SavedGames;Contatos|shell:Contacts;Links|shell:Links;OneDrive|shell:OneDrive
Painel de controle clássico|shell:ControlPanelFolder;Programas e recursos|shell:ChangeRemoveProgramsFolder;Conexões de rede|shell:ConnectionsFolder;Impressoras clássico|shell:PrintersFolder;Ferramentas administrativas|shell:Administrative Tools;Bibliotecas|shell:Libraries;Pasta pública|shell:Public;Downloads públicos|shell:CommonDownloads;Música pública|shell:CommonMusic;Gravações de voz|shell:Voice Recorder
"""

# ── media & system: name | kind:value ────────────────────────────────────────
MEDIA = """
Tocar ou pausar|press:playpause;Próxima música|press:nexttrack;Música anterior|press:prevtrack;Parar música|press:stop;Aumentar volume|press:volumeup;Diminuir volume|press:volumedown;Silenciar|press:volumemute
Volume no máximo|volume:100;Volume alto|volume:80;Volume médio|volume:50;Volume baixo|volume:25;Volume mínimo|volume:5;Volume zero|volume:0
"""

# Verb sets per category (the name is appended).
OPEN_VERBS   = ("abrir {n}", "abra o {n}", "abre o {n}", "iniciar {n}")
CLOSE_VERBS  = ("fechar {n}", "feche o {n}", "fecha o {n}")
SITE_VERBS   = ("abrir {n}", "abra o site {n}", "entrar no {n}", "ir para o {n}")
SEARCH_VERBS = ("pesquisar no {n} {{q}}", "procure no {n} {{q}}", "buscar no {n} {{q}}")
SET_VERBS    = ("abrir configurações de {n}", "configurações de {n}", "abra {n} nas configurações")
KEY_VERBS    = ("{n}", "atalho {n}", "faça {n}")
FOLDER_VERBS = ("abrir pasta {n}", "abra a pasta {n}", "mostrar {n}")


def rows(table: str) -> list[list[str]]:
    out = []
    for line in table.strip().splitlines():
        for item in line.split(";"):
            item = item.strip()
            if item:
                out.append([p.strip() for p in item.split("|")])
    return out


# ── aliases: what people actually call things (skill name → extra names) ─────
# For apps, sites, settings and folders an alias is another NAME ("zap" for
# WhatsApp); for shortcuts and media keys it is a whole PHRASE ("tirar print").
# Single letters and everyday words are left out on purpose: an alias is
# matched as whole words, and "x" or "google" would catch too much.
ALIASES = {
    "Google Chrome": ["chrome"], "Microsoft Edge": ["edge"], "Brave": ["brave browser"],
    "Visual Studio Code": ["vscode", "vs code", "code"], "Prompt de Comando": ["cmd", "prompt"],
    "Explorador de Arquivos": ["explorador", "explorer", "meus arquivos"],
    "Gerenciador de Tarefas": ["task manager"], "Microsoft Teams": ["teams"],
    "Bloco de Notas": ["notepad", "bloco"], "Calculadora": ["calc"],
    "Ferramenta de Captura": ["snipping tool"], "Epic Games Launcher": ["epic", "epic games"],
    "Battle.net": ["battlenet", "battle net"], "Windows Terminal": ["terminal"], "OBS Studio": ["obs"],
    "Adobe Acrobat": ["acrobat"], "Minecraft Launcher": ["minecraft"], "Unity Hub": ["unity"],
    "WhatsApp": ["zap", "whats", "zapzap"], "Microsoft Store": ["loja", "loja do windows"],
    "Locally Uncensored": ["lu"], "DaVinci Resolve": ["davinci"], "Premiere Pro": ["premiere"],
    "After Effects": ["after"], "Riot Client": ["riot", "lol", "league of legends", "valorant"],
    "Xbox": ["app do xbox"], "Docker Desktop": ["docker"], "GitHub Desktop": ["github desktop"],
    "Facebook": ["face", "fb"], "Instagram": ["insta"], "X Twitter": ["twitter"],
    "YouTube": ["yt"], "WhatsApp Web": ["zap web", "whats web"], "Gmail": ["email", "meu email"],
    "Google Drive": ["drive"], "Google Maps": ["maps"], "Google Tradutor": ["tradutor"],
    "Google Agenda": ["agenda"], "Mercado Livre": ["mercadolivre"], "Magazine Luiza": ["magalu"],
    "Prime Video": ["amazon prime", "prime"], "Disney Plus": ["disney", "disney+"],
    "ChatGPT Web": ["chat gpt"], "Correios Rastreio": ["rastreio", "correios"],
    "Wi-Fi": ["wifi", "rede sem fio"], "Plano de fundo": ["papel de parede", "wallpaper"],
    "Som": ["audio"], "Windows Update": ["atualizacoes do windows", "atualizar o windows"],
    "Tela": ["monitor", "resolucao da tela"], "Energia e bateria": ["energia"],
    "Captura de tela recortada": ["tirar print", "print", "printar", "captura de tela", "tirar uma foto da tela"],
    "Print da tela inteira": ["print da tela toda"], "Nova aba": ["aba nova", "abrir aba"],
    "Fechar aba": ["fechar essa aba"], "Reabrir aba fechada": ["voltar aba fechada"],
    "Bloquear computador": ["bloquear pc", "bloquear tela", "bloquear o computador"],
    "Mostrar área de trabalho": ["mostrar desktop", "ir para area de trabalho"],
    "Minimizar tudo": ["minimizar janelas", "minimizar todas as janelas"],
    "Tocar ou pausar": ["pausar", "pausar musica", "tocar musica", "continuar musica",
                        "despausar", "pausar video", "dar play", "dar pause"],
    "Próxima música": ["pular musica", "pular", "proxima", "avancar musica", "pular faixa"],
    "Música anterior": ["voltar musica", "musica anterior", "faixa anterior"],
    "Silenciar": ["mutar", "mutar o som", "tirar o som", "mudo"],
    "Aumentar volume": ["mais alto", "aumentar o som", "aumentar o volume"],
    "Diminuir volume": ["mais baixo", "abaixar o volume", "abaixar o som", "baixar o volume"],
    "Downloads": ["meus downloads"], "Documentos": ["meus documentos"], "Lixeira": ["lixo"],
    "Copiar": ["copia isso"], "Colar": ["cola aqui"], "Desfazer": ["desfaz"],
    "Atualizar página": ["recarregar pagina", "recarrega a pagina", "atualizar a pagina"],
}


def make(cat: str, name: str, verbs, steps, description: str) -> dict:
    n = name.lower()
    return {"id": f"{cat}.{slug(name)}", "name": name, "category": cat,
            "description": description,
            "triggers": sorted({v.format(n=n) for v in verbs}),
            "aliases": ALIASES.get(name, []),
            "steps": steps}


def build() -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    out["apps"] = [make("app", n, OPEN_VERBS, [{"kind": "app", "value": n}], f"Abre o {n}.")
                   for (n,) in rows(APPS)]
    out["close_apps"] = [make("close", n, CLOSE_VERBS, [{"kind": "close", "value": n}], f"Fecha o {n}.")
                         for (n,) in rows(APPS)]
    out["sites"] = [make("site", n, SITE_VERBS, [{"kind": "url", "value": u}], f"Abre {u}.")
                    for n, u in rows(SITES)]
    out["searches"] = [make("search", n, SEARCH_VERBS, [{"kind": "url", "value": u}],
                            f"Pesquisa no {n}.") for n, u in rows(SEARCHES)]
    out["windows_settings"] = [make("settings", n, SET_VERBS, [{"kind": "uri", "value": u}],
                                    f"Abre a página {n} das Configurações do Windows.")
                               for n, u in rows(SETTINGS)]
    out["shortcuts"] = [make("keys", n, KEY_VERBS, [{"kind": "keys", "value": k}],
                             f"Aperta {k}.") for n, k in rows(SHORTCUTS)]
    out["folders"] = [make("folder", n, FOLDER_VERBS, [{"kind": "uri", "value": u}],
                           f"Abre a pasta {n}.") for n, u in rows(FOLDERS)]
    out["media"] = []
    for n, kv in rows(MEDIA):
        kind, value = kv.split(":", 1)
        out["media"].append(make("media", n, ("{n}", "ana {n}"),
                                 [{"kind": kind, "value": value}], n + "."))
    return out


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    total, seen = 0, set()
    for name, skills in build().items():
        uniq = []
        for s in skills:
            if s["id"] in seen:
                continue
            seen.add(s["id"])
            uniq.append(s)
        (OUT / f"{name}.json").write_text(
            json.dumps(uniq, ensure_ascii=False, indent=1), encoding="utf-8")
        total += len(uniq)
        print(f"{name:18s} {len(uniq):4d}")
    print(f"{'total':18s} {total:4d}")


if __name__ == "__main__":
    main()
