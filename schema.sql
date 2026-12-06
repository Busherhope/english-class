create table usuarios (
  id serial primary key,
  username text unique not null,
  password_hash text not null,
  nombre text not null,
  rol text not null check (rol in ('admin','alumna'))
);

create table clases (
  id serial primary key,
  fecha date not null default current_date,
  tema text not null,
  notas text
);

create table tareas (
  id serial primary key,
  clase_id int references clases(id) on delete cascade,
  titulo text not null,
  instrucciones text,
  fecha_limite date,
  puntos_max numeric not null default 10
);

create table entregas (
  id serial primary key,
  tarea_id int references tareas(id) on delete cascade,
  alumna_id int references usuarios(id) on delete cascade,
  respuesta text,
  archivo bytea,
  fecha_entrega timestamptz default now(),
  calificacion numeric,
  feedback text,
  unique (tarea_id, alumna_id)
);

create table examenes (
  id serial primary key,
  titulo text not null,
  instrucciones text,
  preguntas jsonb not null,
  publicado boolean not null default false
);

create table intentos (
  id serial primary key,
  examen_id int references examenes(id) on delete cascade,
  alumna_id int references usuarios(id) on delete cascade,
  respuestas jsonb not null,
  auto_score numeric not null default 0,
  manual_score numeric not null default 0,
  puntos_max numeric not null,
  revisado boolean not null default false,
  feedback text,
  fecha timestamptz default now(),
  unique (examen_id, alumna_id)
);

alter table usuarios enable row level security;
alter table clases enable row level security;
alter table tareas enable row level security;
alter table entregas enable row level security;
alter table examenes enable row level security;
alter table intentos enable row level security;