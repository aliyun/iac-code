# DataHub 模板引用与参数约束

返回产品入口：[阿里云流数据处理平台 DataHub](knowledge://clouds/aliyun/products/datahub/datahub.md)。本页只整理入口未展开的引用与参数细节；类型、必填属性、项目依赖写法、已核实输出，以及参数改绑与条件复用的常用判断以入口为准，不在此重复。常规定稿按入口的定稿路径即可完成，不必为复核已核实结论展开本页。ROS 通用结构、函数、条件与输出规则见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)（以 ECS 示例为主），参数规范见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)，仅在入口与本页都未覆盖时再查。

## 输出与条件的边界

- 创建资源与只读查询若类型不同，返回属性按各自资源定义核对，不得混用；DataHub 已核实的创建型输出见入口。`Ref` 引用具体 DataHub 资源时的返回值未被官方资源文档覆盖，需要时按官方文档确认，不得猜测（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)、[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。
- 条件表达式和通用输出字段仍遵循 ROS 规则，DataHub 不因资源受 `Condition` 控制而新增可用输出属性（[ROS Outputs 语法](https://help.aliyun.com/zh/ros/user-guide/outputs)）。
- 模板可能同时声明语义相反的条件（满足即启用、满足即暂停），迁移时按入口口径选中与业务启用时机一致的既有条件，资源与引用它的输出改用同一条件，不沿用草稿中语义相反的绑定（[ROS Resources 语法](https://help.aliyun.com/zh/ros/user-guide/resources)、[ROS Outputs 语法](https://help.aliyun.com/zh/ros/user-guide/outputs)）。

## 参数约束与属性 schema 对齐

- 名称、描述与枚举约束作用于属性最终取值，字面量与参数引用均须满足；各字段规则按入口索引进入对应专题。输入参数问题逐资源核对：调用方明确指定的绑定是否保留；其余参数是否按调用方命名规则；下游引用是否仍指向目标资源/属性；是否误用另一资源的输入约束，不因参数名相近而混用。每个参数只绑定目标资源的对应属性，改绑后回读该属性与下游引用是否仍指向同一目标。Project 与 Topic 同名属性约束不同（`Comment` 的计长单位、`ProjectName` 与 `TopicName` 的首字母规则），不得互套。
- 调用方明确要求某属性经参数传入时，保留该参数与资源属性的 `Ref` 绑定；即使允许取值被收敛到单一值，也用参数 `AllowedValues` 表达限制，不改为字面量硬编码或删除参数（[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- Project 的 `Comment` 经参数传入时仍按解析后的最终字节数核对（口径见[创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/datahub-create-project-and-topic.md)）。若用 `MinLength`/`MaxLength` 预校验，官方参数语法只将其定义为 String 输入值的最小/最大长度，未写明按字符还是字节计数，因此参数层通过不能证明字节数合规，字符数不能当作字节数（[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)、[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)）。
- `TopicName` 参数化与迁移比对按解析后的最终值逐字符校验，英文字母区分大小写，不得大小写归一化，也不得套用项目名的小写首字母模式；判定口径与可选预校验见[迁移与参数化 DataHub 主题名](knowledge://clouds/aliyun/products/datahub/datahub-topic-name-migration.md)。
- 必填参数通过省略 `Default` 落实：创建栈时未传入值且无默认值会报错；`Required` 仅在前端显示必填标记，不影响参数校验。不要因资源属性“必填”而自动补写 `Required: true`，也不要用该字段替代属性最终取值核对（[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 参数 `AssociationProperty` 等元数据只在明确要求时按已确认取值填写；自由文本名称或描述参数无已确认取值时不得臆造。未填写的参数元数据不改变属性约束的核对结果。
- 字段取舍以调用方要求为准：调用方限定只使用要求字段时，仍保留 ROS 必需的 `ROSTemplateFormatVersion`（当前 `2015-09-01`）和调用方要求的 `Parameters`、`Resources`、`Outputs`；模板级与参数级 `Description` 均为可选，未被要求就不写入，参数定义只保留被要求的 `Type` 及 `AllowedValues`、`NoEcho` 等约束字段（[ROS 模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure)、[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。这与上文不主动补写 `Required`、关联元数据、可选预校验同口径。

## 易错边界

- 类型名产品段全大写，写作 `ALIYUN::DATAHUB::Project`、`ALIYUN::DATAHUB::Topic`，与官方资源文档标题一致；文档 URL 中的小写 `datahub` 只是路径写法，不构成另一种类型写法。
- 约束核对以对应 ROS 资源正文为准，schema 摘要仅作辅助：正文与摘要冲突时以正文为准，摘要未列出不等于约束不存在（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)、[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。已覆盖字段按入口与同目录专题的已核实结论判定；未覆盖、冲突或需确认运行现状时查对应官方资源正文，不改用另一资源的约束替代。官方资料临时不可用不改变已核实约束，也不据此判定类型不受支持或约束不存在；未确认项保留官方查询入口与待核实状态，不把失败当作无约束。资源或属性范围未确认时仅使用已确认的类型与属性，不推断未确认字段，也不主动为可选属性补默认值。
