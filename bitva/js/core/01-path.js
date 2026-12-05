/* Путь героя: 12 этапов, 3 акта */
const STAGES = [
  {id:"ordinary", name:"Обычный мир", short:"Мир", act:0},
  {id:"call", name:"Зов", short:"Зов", act:0},
  {id:"refusal", name:"Отказ от зова", short:"Отказ", act:0},
  {id:"mentor", name:"Наставник", short:"Наставник", act:0},
  {id:"threshold", name:"Порог", short:"Порог", act:0},
  {id:"trials", name:"Испытания и союзники", short:"Испытания", act:1},
  {id:"approach", name:"Приближение", short:"Подход", act:1},
  {id:"ordeal", name:"Главное испытание", short:"Испытание", act:1},
  {id:"reward", name:"Награда", short:"Награда", act:1},
  {id:"road", name:"Дорога назад", short:"Дорога", act:2},
  {id:"resurrection", name:"Воскрешение", short:"Босс", act:2, boss:true},
  {id:"return", name:"Возвращение с эликсиром", short:"Эликсир", act:2, last:true},
];
const MINION_STATS = {guard:{hp:0.32, atk:0.72, role:"Страж"}, mob:{hp:0.4, atk:0.7, role:"Приспешники"}, lt:{hp:0.55, atk:0.85, role:"Правая рука злодея"}};
const MINION_KIT = {sp:{name:"", text:""}, special(f,a,d,dmg){return dmg}};

