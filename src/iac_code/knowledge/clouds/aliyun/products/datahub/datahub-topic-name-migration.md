# 迁移与参数化 DataHub 主题名

变更既有主题时，先查[保护既有 DataHub 主题配置](knowledge://clouds/aliyun/products/datahub/datahub-topic-config-protection.md)确认接管与更新边界。

## 主题名最终值规则

`TopicName` 必填且不可更新，长度 3～64 个字符。首字符为英文字母，其余可用英文字母、数字或下划线，区分大小写（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。

按最终值校验。`Ref` 参数以本次传入值为准，未传时才用 `Default`，详见[DataHub 模板引用与参数约束](knowledge://clouds/aliyun/products/datahub/datahub-template-checks.md)。

## 与项目名规则的区分

- `ALIYUN::DATAHUB::Project` 的 `ProjectName` 要求 3～32 个字符、以小写英文字母开头（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)）。该规则只作用于项目名本身，包括 Topic 的 `Properties.ProjectName` 所指向的目标项目名。

- Topic 的 `Properties.ProjectName` 须与目标项目名完全一致。项目命名和描述规则见[创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/datahub-create-project-and-topic.md)。

## 大小写敏感与迁移比对

- 英文字母区分大小写，且作用于名称中每一个字母，不只是首字母：`MyTopic` 与 `mytopic`（首字母不同）、`MyTopic` 与 `Mytopic`（中间字母不同）都是不同主题名，可能各自合法但不可互换，也不是同一资源的两种写法。
- 查重、迁移与参数校验均逐字符比对。不要转换大小写或启用忽略大小写的正则标志。
- 判定是否指向同一主题要同时核对归属：`ProjectName` 与 `TopicName` 两个最终值都逐字符一致（含大小写）才是同一目标；只比对主题名不足以确认归属。项目名同样区分大小写，其“小写首字母”只约束首字母，比对目标项目名时也不得做大小写归一化。

## 参数预校验（可选）

仅当调用方或模板编写方明确要求增加校验字段时，可把参数约束与已核实规则对齐（[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）：

- 长度用 `MinLength: 3`、`MaxLength: 64`；字符规则用与官方一致的 `AllowedPattern`，例如 `^[A-Za-z][A-Za-z0-9_]{2,63}$`（首字母英文字母、总长 3～64、仅字母/数字/下划线）；不得写成强制小写首字母的模式（如 `^[a-z]` 开头），也不得为该表达式加忽略大小写标志。
- 若调用方要求用 `AllowedValues` 枚举主题名，逐项照抄既有名称的原始大小写，不得把大小写变体并列为“等价写法”，也不得补入归一化后的名称。
- 这是可选预校验，不改变资源本身约束，也不能替代最终取值核对；未被明确要求时不要主动补写。形式校验不等于迁移核对：`AllowedPattern`、`MinLength`、`MaxLength` 不能证明目标主题存在、属于目标项目或可被栈接管，仍须按目标 `ProjectName` 与 `TopicName` 逐字符精确核对实际环境。

## 复核样例

完整约束见[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)。

- 合法：`MyTopic`（首字母大写）、`a12`（3 字符下边界）、`MyTopic` 后接 57 个 `0` 得到的 64 字符名称（上边界）。
- 仅大小写不同：`MyTopic`/`mytopic`、`MyTopic`/`Mytopic` 都判为不同名称，不可互换或归一化比对；差异在首字母还是中间，结论相同。主题名相同但 `ProjectName` 不同，或项目名仅大小写不同，都不判为同一主题。
- 非法：`ab`（不足 3 字符）、64 字符名称再接 1 个 `0` 得到的 65 字符名称（超上限）、`1orders`（数字开头）、`_orders`（下划线开头）、`order-stream`、`order.events`（连字符、点不在允许字符内）、`订单主题`（非 ASCII）、含空格的名称。
