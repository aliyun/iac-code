# 迁移与参数化 DataHub 主题名

返回产品入口：[阿里云流数据处理平台 DataHub](knowledge://clouds/aliyun/products/datahub/datahub.md)。本页是主题名与项目名规则、大小写比对与名称参数预校验的唯一口径；不可更新属性、创建与接管区分、服务伸缩与模板变更的区分见[保护既有 DataHub 主题配置](knowledge://clouds/aliyun/products/datahub/datahub-topic-config-protection.md)。

## 何时采用

把既有 DataHub 主题迁入 ROS 模板、把 `TopicName` 做成参数由调用方传入，或比对主题名称、确认模板不会误建误改既有主题时，按本页核对。新建主题同样适用本页命名规则。核心风险是套用 Project 的命名规则，或把仅大小写不同的主题名当作可互换名称。

## 主题名最终值规则

官方资源正文对 `TopicName` 的约束（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）：必填且官方标记不允许更新；长度 3～64 个字符（按字符计而非字节，3 与 64 是合规边界，2 或 65 不合规）；以英文字母开头（首字母大写或小写均可，数字或下划线开头不合规）；仅允许英文字母、数字、下划线 `_`，英文字母区分大小写，连字符 `-`、点 `.`、空格、中文等不在官方允许字符内。

判定对象是解析后的最终取值：字面量按字面值，`Ref` 参数按调用方最终传入值；参数名、默认值或参数声明都不能替代最终值核对。参数带 `Default` 时以调用方本次实际传入值为准，未传入才落到默认值；只校验默认值不能证明本次部署合规（参数必填与默认值语义见[DataHub 模板引用与参数约束](knowledge://clouds/aliyun/products/datahub/datahub-template-checks.md)）。

## 与项目名规则的区分

- `ALIYUN::DATAHUB::Project` 的 `ProjectName` 要求 3～32 个字符、以小写英文字母开头（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)）。该规则只作用于项目名本身，包括 Topic 的 `Properties.ProjectName` 所指向的目标项目名。
- `TopicName` 不套用项目名规则：首字母大写的主题名合法，不得因项目规则拒绝或把主题名首字母改写为小写，也不得把项目名的 3～32 长度上限套到主题名。两套规则按字段分别适用，不得互相套用。
- 逐资源绑定：`TopicName` 按主题规则核对；Topic 的 `Properties.ProjectName` 是目标项目名，按 Project 的 3～32 字符、小写首字母规则核对，须与目标项目名完全一致（项目命名与描述口径见[创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/datahub-create-project-and-topic.md)）。

## 大小写敏感与迁移比对

- 英文字母区分大小写，且作用于名称中每一个字母，不只是首字母：`MyTopic` 与 `mytopic`（首字母不同）、`MyTopic` 与 `Mytopic`（中间字母不同）都是不同主题名，可能各自合法但不可互换，也不是同一资源的两种写法。
- 迁移比对、存在性查重与参数校验必须逐字符精确匹配、保留大小写，不得做大小写归一化：不做 `lower()`/`upper()` 折叠，不做忽略大小写比较，不在正则中加忽略大小写标志，也不“只统一首字母、其余照抄”。把大小写变体当作同一名称，可能误绑错误主题或新建重复主题。
- 判定是否指向同一主题要同时核对归属：`ProjectName` 与 `TopicName` 两个最终值都逐字符一致（含大小写）才是同一目标；只比对主题名不足以确认归属。项目名同样区分大小写，其“小写首字母”只约束首字母，比对目标项目名时也不得做大小写归一化。
- 把既有主题名改成大小写变体不是“同名复用”：按变体名创建会指向另一个主题，可能误建资源而非保护既有主题。迁入既有主题时，模板/参数最终值须与既有主题名逐字符一致（含大小写），并以既有资源的项目名与主题名为比对基准；该名称是否已有主题须按实际环境核实，不得默认等价或互换。

## 参数预校验（可选）

仅当调用方或模板编写方明确要求增加校验字段时，可把参数约束与已核实规则对齐（[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）：

- 长度用 `MinLength: 3`、`MaxLength: 64`；字符规则用与官方一致的 `AllowedPattern`，例如 `^[A-Za-z][A-Za-z0-9_]{2,63}$`（首字母英文字母、总长 3～64、仅字母/数字/下划线）；不得写成强制小写首字母的模式（如 `^[a-z]` 开头），也不得为该表达式加忽略大小写标志。
- 若调用方要求用 `AllowedValues` 枚举主题名，逐项照抄既有名称的原始大小写，不得把大小写变体并列为“等价写法”，也不得补入归一化后的名称。
- 这是可选预校验，不改变资源本身约束，也不能替代最终取值核对；未被明确要求时不要主动补写。形式校验不等于迁移核对：`AllowedPattern`、`MinLength`、`MaxLength` 不能证明目标主题存在、属于目标项目或可被栈接管，仍须按目标 `ProjectName` 与 `TopicName` 逐字符精确核对实际环境。

## 复核样例（常见示例）

以下为常见示例，完整定义以[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)为准：

- 合法：`MyTopic`（首字母大写）、`a12`（3 字符下边界）、`MyTopic` 后接 57 个 `0` 得到的 64 字符名称（上边界）。
- 仅大小写不同：`MyTopic`/`mytopic`、`MyTopic`/`Mytopic` 都判为不同名称，不可互换或归一化比对；差异在首字母还是中间，结论相同。主题名相同但 `ProjectName` 不同，或项目名仅大小写不同，都不判为同一主题。
- 非法：`ab`（不足 3 字符）、64 字符名称再接 1 个 `0` 得到的 65 字符名称（超上限）、`1orders`（数字开头）、`_orders`（下划线开头）、`order-stream`、`order.events`（连字符、点不在允许字符内）、`订单主题`（非 ASCII）、含空格的名称。

官方摘录未覆盖的细节按 Topic 资源文档当前正文核对，不凭字段名或摘要缺失推断约束不存在。
