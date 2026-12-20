# 创建 DashVector 集群

返回主入口：[向量检索服务 DashVector](knowledge://clouds/aliyun/products/dashvector/dashvector.md)。

## 前置核对路径

按环境条件新建向量检索集群时，先按决策先后定位信息，不要先通读各专题再拼顺序。单项属性合法不算完成；创建路径（第 1–2 步）、配置约束（第 3 步）、条件传播（第 4 步）依次核对完才算完成。复核也按第 1→4 步给出对应入口，且不把 `IgnoreExisting` 的默认值或完整行为当作已知。各步要点已内联；链接专题仅在对应决策需要深入时打开，不为走完路径而通读：

1. **是否创建**：确认 DashVector 服务已开通、本分支确实走新建路径，并按环境条件决定是否创建——见本页[能力与前提](#能力与前提)与[按环境条件创建](#按环境条件创建)。
2. **同名冲突与处理开关**：新建前核对同账户内 `ClusterName` 是否已存在；`IgnoreExisting` 的默认值与完整行为按待核实边界处理，启用前先核实——要点即本条，仅当确实要容忍同名或启用该开关时，才读[复用已有集群](knowledge://clouds/aliyun/products/dashvector/reuse-and-outputs.md#复用已有集群)。
3. **配置约束**：核对名称格式、`ClusterType` 字面值与副本范围，并确认参数绑定没有误接其他资源输入——硬约束见主入口[「关键约束」](knowledge://clouds/aliyun/products/dashvector/dashvector.md#关键约束)与本页[参数化](#参数化)；仅当需要规格字面值清单或做规格族取舍时，才读[选择集群规格与副本数](knowledge://clouds/aliyun/products/dashvector/dashvector-cluster-sizing.md#clustertype-字面值清单与判定条件)。
4. **条件传播**：逐个检查直接引用集群输出属性的下游资源与 Output 条目是否被等价或更严格条件覆盖，或已改接经核实的替代输入——见本页[条件创建的下游依赖决策](#条件创建的下游依赖决策)。

## 能力与前提

`ALIYUN::DashVector::Cluster` 创建一个向量检索集群，可独立声明，[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)未声明对其他 ROS 资源的强制依赖。使用前需开通 DashVector 服务（[开通向量检索服务DashVector](https://help.aliyun.com/zh/document_detail/2568083.html)）。三个必填属性确定集群身份与容量（硬约束见主入口「关键约束」，规格与副本选择见[选择集群规格与副本数](knowledge://clouds/aliyun/products/dashvector/dashvector-cluster-sizing.md)）；创建后应用通过输出属性接入（见[复用已有集群与引用输出](knowledge://clouds/aliyun/products/dashvector/reuse-and-outputs.md)）。

## 参数化

- 名称、规格由 `String` 参数、副本数由 `Number` 参数承载，属性内用 `Ref` 引用。
- **必填 = 省略 `Default`；参数字段集以调用方明确要求为准，合法≠该写**：官方 `Default` 语义是未传值就用默认值、没有定义默认值则 ROS 报错，要求调用方显式传值就省略 `Default`（[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。`Required` 仅在前端体现效果、不影响参数验证：补 `Required: true` 既不变必填也不校验取值，调用方未要求时写入还属多写字段。调用方限定参数字段集时，每个参数只写其明确要求的字段（类型、`Default`、`AllowedValues`、`NoEcho`、指定元数据等）；复核时逐个参数比对字段集，删除未要求的 `Required` 等元数据，确认必填参数确实没有 `Default`。
- 每个必填属性绑定承载该属性语义的输入；逐项核对 `Ref` 指向的参数确实承载该属性的值，不要把另一资源或另一属性的输入误接到当前属性。调用方明确指定参数名或绑定时，以调用方绑定为准，不套用其他资源的输入命名。
- **参数约束可选，且不替代资源属性约束**：需要前置校验时，参数侧可用 `AllowedPattern`/`MinLength`/`MaxLength`（名称）、`AllowedValues`（规格）、`MinValue`/`MaxValue`（副本）（[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)），传入值仍须满足主入口「关键约束」的格式、枚举与范围。**「指定的取值限制用 `AllowedValues`」只指调用方明确写出的输入侧取值限制**：调用方点名取值集合或要求限定某参数输入，才按其点名集合写 `AllowedValues`；资源 schema 自带的 `AllowedValues`、范围或正则是属性取值合法性合同，已由资源合同保证，不构成这种指定，「按资源定义补齐必填属性」也不是复制枚举的要求。调用方未点名且无前置校验需要时不补写约束字段；自行补上的 `AllowedValues`、`MinValue`/`MaxValue`、`AllowedPattern` 均属未要求字段——取值全合法也不等于字段被要求，复核时删除，也不必为复制枚举另读规格专题。字段取舍只依据调用方明确文字与已声明的设计需要，不按猜测的偏好补写。
- 只声明必填与确需的属性，不主动补齐可选默认值（如 `IgnoreExisting`）；使用 `Label`、`AssociationProperty` 等参数元数据前先查官方[模板结构](https://help.aliyun.com/zh/ros/user-guide/template-syntax-1/)核实语法。

## 按环境条件创建

条件创建是 ROS 通用能力（[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)），常用于只在指定环境创建集群：

- 声明选择器 `String` 参数，`AllowedValues` 列出环境值；每个环境值定义一个条件，用 `Fn::Equals` 比较，惯用写法第一个操作数为 `{"Ref": "<选择器参数>"}`，第二个为对应环境字面量。
- 集群资源与它的输出条目各自通过 `"Condition": "<条件名>"` 绑定同一条件：条件为 false 时该分支不创建集群，绑定同一条件的 Output 条目也不再输出。**这只保护集群资源与该 Output 条目，不会自动保护读取集群属性的其他资源**（见下「条件创建的下游依赖决策」）。
- 条件定义的最外层只能是 `Fn::Equals`、`Fn::And`、`Fn::Or`、`Fn::Not`；`Ref`（仅参数引用）、`Fn::If`、`Fn::Select` 等只能作为操作数，不能放在最外层，条件名也不可重复（[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)）。条件中可以引用已定义的其他条件，官方示例直接把条件名作为 `Fn::And`/`Fn::Or` 的操作数。

条件定义的最短片段（`<...>` 为占位符）：

```json
{"Conditions": {"<条件名>": {"Fn::Equals": [{"Ref": "<选择器参数>"}, "<环境值>"]}}}
```

## 条件创建的下游依赖决策

条件只作用于显式绑定它的实体：官方[资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)说明「只有Condition所指定的条件值为True时，才会创建此资源」，[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)说明在 Resources 与 Outputs 中通过 `Condition` 字段或 `Fn::If` 逐个关联条件。条件不会沿 `Ref`/`Fn::GetAtt` 引用链传播：给集群和输出绑条件，只决定「集群是否创建」与「该输出是否输出」。

- **易错边界**：`ALIYUN::DashVector::Cluster` 的返回值只有 `Endpoint`、`InstanceId`、`ClusterName`（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)），都要等集群创建后才可取。环境条件使集群不创建时，下游资源若仍**无条件**用 `Fn::GetAtt` 读这三个属性，该分支没有取值来源，引用无法解析，模板在该分支不可用；无条件引用该集群属性的 Output 条目同样悬空。「输出已条件化」不等于「下游引用安全」。
- **`DependsOn` 不是保护**：官方[资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)明确「允许DependsOn依赖的资源Condition为False，为False时不影响该资源的创建」。`DependsOn` 只表达创建顺序、不提供属性值；给下游补 `DependsOn` 指向被跳过的集群，下游照样创建、照样缺连接值，不能替代条件或替代输入。
- **「下游带了条件」也不等于安全**：下游条件必须与集群条件在同一分支同真同假，或下游条件成立必然蕴含集群条件成立。两个不同环境条件可能一真一假，此时引用照样悬空；只看到下游自带某个 `Condition` 不足以放行。需要下游用不同条件时，可用 `Fn::And` 把集群条件名纳入下游条件（如 `{"Fn::And": ["<集群条件名>", "<其他条件>"]}`），保证「下游成立 ⇒ 集群成立」；条件组合写法见上「按环境条件创建」。
- **评审口径**：凡「集群条件为 false 且下游无条件引用其输出属性」，判为**需修改**。两种保护要分别落实——「输出受条件保护」指 Output 条目自带 `Condition`，或在 `Value` 中用 `Fn::If` 给出该分支可用的替代值；「下游资源受条件保护」指消费该属性的资源自身带等价于或蕴含集群条件的 `Condition`，或其连接属性用 `Fn::If` 在该分支给出可用值。逐个下游资源核对它引用了本集群哪个输出属性、自身条件是否等价于或蕴含集群条件；只检查输出是否条件化、或只给下游补 `DependsOn`，都不足以判定安全。
- **决策一：直接消费者共享同一条件**。给直接消费这三个输出的资源与输出条目绑定与集群相同的条件，与集群同生共死；下游还有自己的消费者时，沿引用链逐层同样处理。最短片段（`<...>` 为占位符，类型与属性以对应资源定义为准，非完整模板）：

```json
{"Type": "<下游资源类型>", "Condition": "<同一条件名>", "Properties": {"<连接属性>": {"Fn::GetAtt": ["<集群逻辑ID>", "Endpoint"]}}}
```

- **决策二：改接经核实的替代输入**。下游必须在集群被跳过的分支继续工作时，用 `Fn::If`（条件名、成立时的值、不成立时的值）给出该分支仍可获得的值，并按属性语义对应，不能互相顶替：
  - `ClusterName` 本身是资源输入属性：仅当消费者只需要名称字符串且该名称已由参数明确承载时，可直接 `Ref` 该 `String` 参数；若要求读取资源实际返回的 `ClusterName`，仍须 `Fn::GetAtt` 并让下游受条件保护，不能用输入参数顶替返回值。
  - `Endpoint`、`InstanceId` 是创建后才有的返回值，只能来自实际存在的集群：复用既有集群时由 `String` 参数传入已核实的接入地址或实例 ID 并以 `Ref` 引用（见[复用已有集群与引用输出](knowledge://clouds/aliyun/products/dashvector/reuse-and-outputs.md)），或改接经官方文档核实能返回所需值的其他资源输出。
  - 替代来源先核实合法性与在该分支的可用性再写入；不臆造连接地址或引用字段，也不把参数放进 `Fn::GetAtt` 第一元素。若该属性在不成立分支应当不存在，用 `{"Ref": "ALIYUN::NoValue"}` 作为 `Fn::If` 该分支的值（官方[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)示例用法）。注意[伪参数](https://help.aliyun.com/zh/ros/user-guide/pseudo-parameters)的语义：`ALIYUN::NoValue` 用于**可选属性**时删除该属性，用于**必选属性**时按类型取默认值（String 为空字符串、Integer 为 0、数组为空数组）。因此**必填的连接属性不能用它兜底**——那会静默写入空地址或空 ID 而不是报错；必填连接属性只能随集群条件或等价、更严格的条件跳过，或改接经核实的替代值。
- **分支自查**：把选择器参数依次取遍 `AllowedValues`，逐个分支确认被跳过的集群没有留下悬空引用；集群条件为 false 时，下游条件也须为 false，或该分支已改接经核实的可用替代值。

属性硬约束与字段核实顺序见主入口「关键约束」「操作与排查」。
