# 引用管道 ID 与条件生效

产品入口：[媒体处理 MPS](knowledge://clouds/aliyun/products/mps/mps.md)。本页说明同栈新建 `ALIYUN::MPS::Pipeline` 后，如何在作业与栈输出中正确引用管道 ID、资源按条件启用时输出的生效条件，以及参数接入与必填表达的规则。创建期的类型选型见[创建管道时定型管道类型](knowledge://clouds/aliyun/products/mps/pipeline-type-selection.md)；复用已有管道与同栈新建的取舍见产品入口。

## 创建与只读查询的返回属性边界

- `ALIYUN::MPS::Pipeline` 是创建型资源，由栈新建并管理管道，没有「只查询不创建」的用法；官方定义的 `Fn::GetAtt` 返回属性只有 `PipelineId`（管道 ID）。`Name`、`State`、`Speed` 等是输入属性，不是返回属性，不能当作 `Fn::GetAtt` 的第二个元素（[Pipeline schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-pipeline#concept-1f67278)）。
- `ALIYUN::MPS::TranscodeJob` 的官方返回属性只有 `JobIds`；`Outputs` 是输入属性（输出配置列表），不是返回属性（[TranscodeJob schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-transcodejob)）。
- 只需要使用已有管道、不由栈创建时，不声明 Pipeline 资源，由调用方以 String 参数提供真实管道 ID；不要为读取 ID 而新建占位管道。

## 逻辑 ID 由调用方点名时原样采用

- `Fn::GetAtt` 的第一个元素是 `Resources` 中声明的键名（资源逻辑 ID），不是资源类型短名。只有调用方未点名时才按类型短名等惯例命名；调用方点名后，点名的名称就是逻辑 ID，逐字用作 `Resources` 键名。
- 点名常见句式是「〈名称〉对应〈产品〉的〈资源〉」：「对应」之前的主语是调用方给资源起的逻辑 ID，「对应」之后的宾语只说明该资源是什么类型。例如「A 对应 MPS 的 Pipeline」表示 `Resources` 键名为 `A`、`Type` 为 `ALIYUN::MPS::Pipeline`；不要反过来把宾语里的类型词 `Pipeline` 当键名。
- 主语即使看似动词、输出或交付用语，也仍是资源名，不是动作描述；把点名的资源名理解为普通描述、改用「更像资源名」的类型短名，是引用错误，不是命名风格差异。一旦声明键名，作业属性、栈输出、依赖声明中所有指向该资源的引用都用同一键名。
- 资源点名与输出点名相互独立：调用方另给输出起名时，该名称只作 `Outputs` 键名；资源键名仍取自资源点名句，两者不互相推导，也不要用输出名或类型词替代资源键名。交叉验证：输出等派生名称若由某个点名词加后缀构成，该词通常就是被点名的资源逻辑 ID；专用参数名可以与逻辑 ID 无关，不要用参数前缀反推逻辑 ID。
- `Fn::GetAtt` 第二个元素只能取该类型官方返回属性列表中的名称（Pipeline 即 `PipelineId`）。不要用输入参数、`Ref` 资源自身、逻辑 ID 字符串或管道名称替代返回值；输入参数承载的是调用方输入，不能替代资源实际返回的 ID。

## 条件生效与输出对齐

- 资源声明 `Condition` 后，条件为假时不创建该资源；读取其返回属性的输出必须声明同一条件，否则条件为假时 `Fn::GetAtt` 无法解析，栈操作失败（[Conditions](https://help.aliyun.com/zh/ros/user-guide/conditions)、[Outputs](https://help.aliyun.com/zh/ros/user-guide/outputs)）。
- 同一条件同时控制资源与多个输出时，逐个输出声明该条件，不要只给资源或部分输出加条件；条件本身在顶层 `Conditions` 段声明一次，资源与输出按键名绑定。

## 参数接入与必填表达

- 调用方以专用参数绑定某属性时，按官方属性类型用该参数接入，同一属性不再另设重复参数；只有未被点名的其余参数才按调用方给定的命名规则命名，不要套用另一资源的输入或参数名。
- 「必填参数」的落地方式是不设置 `Default`：官方语义是无默认值的参数在创建栈时必须传值，否则报错。`Required` 是可选的前端字段，官方明确「仅在前端体现效果，并不影响参数的验证」；把调用方所说的「必填」翻译成补写 `Required` 字段，既不实现必填，也添加了未被点名的字段。仅当调用方按字段名明确要求 `Required` 时才写入（[Parameters 语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 参数定义保持最小：除 `Type` 与调用方按字段名明确指定的字段外，不自行添加 `Required`、`Description`、`Label`、`AssociationProperty` 等元数据；`AllowedValues`、`NoEcho`、默认值等同样只在调用方明确给出时写入。调用方要求「仅使用要求的字段/最小定义」时，把语义映射到对应机制（必填→无 `Default`、取值限制→`AllowedValues`、Json 敏感→`NoEcho`），不要为同一语义再叠加显示字段。
- 出现输入参数问题时逐个资源核对：调用方明确绑定的参数是否逐一接入对应属性、未点名参数的命名与类型是否符合给定规则、下游引用是否误用另一资源的输入，以及参数定义里是否混入未被要求的字段（如 `Required`）。

## 排查路径

- 回读核对以调用方点名的名称为基准，逐字比对资源键名、输出键名与点名句的对应关系；模板内部自洽（键名、引用、条件互相一致）不代表符合点名要求。资源键名恰好等于类型短名而调用方另有点名名称时，即属选错引用目标；此时输出引用、资源与属性、条件分支三类问题会同时出现且同源于这一个键名，先查键名来源再查其他。发现键名取错须同步改正资源键名、`Fn::GetAtt` 第一元素与所有引用、条件核对对象，不能只改其中一处。
- 出现输出引用报错、资源与属性对不上或条件分支行为异常时，逐项核对：`Fn::GetAtt` 第一个元素是否与 `Resources` 键名逐字一致，且该键名是否就是调用方点名的名称；第二个元素是否在该类型官方返回属性列表内；输出与资源是否声明了同一 `Condition`。
- 再核对输入侧：作业 `PipelineId` 是否指向真实管道 ID（同栈新建用 `Fn::GetAtt`，复用用参数传入），不要把管道名称、bucket 名称或逻辑 ID 字符串当作管道 ID。输入参数本身的问题按上文「参数接入与必填表达」逐项核对。
