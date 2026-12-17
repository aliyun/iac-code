# DataHub 模板引用与参数约束

返回产品入口：[阿里云流数据处理平台 DataHub](knowledge://clouds/aliyun/products/datahub/datahub.md)。资源依赖与命名约束见[创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/datahub-create-project-and-topic.md)；记录类型与存储配置见[主题记录类型与存储配置](knowledge://clouds/aliyun/products/datahub/datahub-topic-record-settings.md)；主题名迁移比对与大小写规则见[迁移与参数化 DataHub 主题名](knowledge://clouds/aliyun/products/datahub/datahub-topic-name-migration.md)。

本页只整理 DataHub 专属的引用与参数判断；ROS 模板的通用结构、函数用法、条件与输出规则见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)，参数规范见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)，二者在通用写法不确定时再查。

## 资源归属与输出引用

- Topic 的 `Properties.ProjectName` 必须是目标 Project 的名称。复用已有项目时可用 String 参数或字面量；同栈创建时应使用 Project 的 `ProjectName` 输出属性，这会建立对 Project 的引用依赖。只靠名称字面量且仍需固定创建顺序时，才使用 `DependsOn`（[ROS Resources 语法](https://help.aliyun.com/zh/ros/user-guide/resources)）。
- 可用 `Fn::GetAtt` 输出属性以[创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/datahub-create-project-and-topic.md)页的已核实清单为准；输出读取资源实际返回属性，不用输入参数替代（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)、[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。
- `Ref` 引用具体 DataHub 资源时的返回值未被官方资源文档覆盖，需要时按官方文档确认，不得猜测；创建资源与只读查询若类型不同，返回属性按各自资源定义核对，不得混用。跨资源取属性优先使用已核实的 `Fn::GetAtt` 输出。
- 资源受 `Condition` 控制且输出引用该资源时，输出须声明相同 `Condition`；条件表达式和通用输出字段仍遵循 ROS 规则，DataHub 不因此新增可用输出属性（[ROS Outputs 语法](https://help.aliyun.com/zh/ros/user-guide/outputs)）。
- 启用时机按条件表达式的比较取值判断，不按条件名称或草稿现状推断：模板可能同时声明语义相反的条件（满足即启用、满足即暂停），迁移时选中与业务启用时机一致的既有条件，资源与引用它的输出改用同一条件，不沿用草稿中语义相反的绑定。调用方要求复用既有条件时直接引用已声明的条件，不新建同义条件；改绑不等于删除其他条件声明，未被要求删除的条件按调用方要求保留（[ROS Resources 语法](https://help.aliyun.com/zh/ros/user-guide/resources)、[ROS Outputs 语法](https://help.aliyun.com/zh/ros/user-guide/outputs)）。

## 参数约束与属性 schema 对齐

- 名称、描述与枚举约束作用于属性最终取值：无论来自字面量还是参数引用，都须满足[创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/datahub-create-project-and-topic.md)页的命名与描述约束、[主题记录类型与存储配置](knowledge://clouds/aliyun/products/datahub/datahub-topic-record-settings.md)页的 `RecordType` 约束，以及[迁移与参数化 DataHub 主题名](knowledge://clouds/aliyun/products/datahub/datahub-topic-name-migration.md)页的 `TopicName` 规则。
- 输入参数问题逐资源核对：调用方明确指定的绑定是否保留；其余参数是否按调用方命名规则；下游引用是否仍指向目标资源/属性；是否误用另一资源的输入约束。每个参数只绑定目标资源的对应属性，改绑定后回读该属性与下游引用是否仍指向同一目标。Project 与 Topic 同名属性约束不同（`Comment` 的计长单位、`ProjectName` 与 `TopicName` 的首字母规则），不得互套；下游取值使用资源实际返回属性，不用输入参数替代返回值。
- 调用方明确要求某属性经参数传入时，保留该参数与资源属性的 `Ref` 绑定；即使允许取值被收敛到单一值，也用参数 `AllowedValues` 表达限制，不改为字面量硬编码或删除参数（[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 调用方改用另一个输入参数时，把该属性的 `Ref` 指向调用方指定的参数，并按新参数的最终值重新核对属性约束与下游引用。“保留原参数”指保留其参数声明，不是保留原绑定，也不是继续用旧参数取值；要求保留的参数即使不再被任何资源或输出引用也保留声明，不因其未被引用而删除。其余参数仍按各自服务的资源属性规则核对，不因参数名相近而混用另一资源的输入（[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- Project 的 `Comment` 经参数传入时，仍按解析后的最终字节数核对；空值、不足 3 字节、超过 1024 字节不合规。若用 `MinLength`/`MaxLength` 预校验，官方参数语法只将其定义为 String 输入值的最小/最大长度，未写明按字符还是字节计数，因此参数层通过不能证明字节数合规，字符数不能当作字节数（[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)、[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)）。
- `TopicName` 参数化与迁移比对按解析后的最终值逐字符校验，英文字母区分大小写，不得做大小写归一化，也不得套用项目名的小写首字母模式；判定口径与复核样例见[迁移与参数化 DataHub 主题名](knowledge://clouds/aliyun/products/datahub/datahub-topic-name-migration.md)。
- 名称类属性经参数传入且调用方或模板编写方允许增加校验字段时，可将参数约束与已核实属性 schema 对齐：长度用 `MinLength`/`MaxLength`，字符规则用 `AllowedPattern`，枚举用 `AllowedValues`；模式必须与官方规则一致，不得引入忽略大小写的写法（主题名示例见[迁移与参数化 DataHub 主题名](knowledge://clouds/aliyun/products/datahub/datahub-topic-name-migration.md)）。这是可选预校验，不改变资源本身的约束，也不能替代最终取值核对；未被明确要求时不要主动补写。
- 必填参数通过省略 `Default` 落实：创建栈时未传入值且无默认值会报错；`Required` 仅在前端显示必填标记，不影响参数校验。不要因资源属性“必填”而自动补写 `Required: true`，也不要用该字段替代属性最终取值核对（[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 参数 `AssociationProperty` 等元数据只在明确要求时按已确认取值填写；自由文本名称或描述参数无已确认取值时不得臆造。未填写的参数元数据不改变属性约束的核对结果。
- 字段取舍以调用方要求为准：调用方限定只使用要求字段时，仍保留 ROS 必需的 `ROSTemplateFormatVersion`（当前 `2015-09-01`）和调用方要求的 `Parameters`、`Resources`、`Outputs`；模板级与参数级 `Description` 均为可选，未被要求就不写入，参数定义只保留被要求的 `Type` 及 `AllowedValues`、`NoEcho` 等约束字段（[ROS 模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure)、[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。这与上文不主动补写 `Required`、关联元数据、可选预校验同口径。

## 查证顺序与易错边界

- 约束核对以对应 ROS 资源正文为准，schema 摘要仅作辅助：正文与摘要冲突时以正文为准；摘要未列出不等于约束不存在（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)、[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。
- 已覆盖字段先按本页、同目录专题和已引用的官方资源正文判定：类型名、必填与可选属性清单（见[创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/datahub-create-project-and-topic.md)）、`ProjectName`/`TopicName` 命名数值、`Comment` 计长单位、`RecordType` 取值与 `Fn::GetAtt` 输出清单都在此列，均已按官方正文核实。未覆盖的字段、取值或正文冲突查对应官方资源正文，不改用另一资源的约束替代。
- 官方资料临时不可用不改变资源类型与属性约束，也不据此判定类型不受支持或约束不存在：已引用官方正文覆盖的字段按正文判定，仍需在线确认的字段保留官方查询入口。
- 输出值必须来自官方已核实的返回属性；不能用输入参数、另一个资源的属性或未确认的 `Ref` 资源返回值替代。
- 复用项目与同栈创建的区别在 Project 是否声明为资源，不在 Topic 的产品归属规则；两种模式下 Topic 的 `Properties.ProjectName` 都必须是同一个目标项目名。
- 资源或属性范围未在官方资源文档中确认时，先核对对应资源文档；仅使用已确认的资源类型与属性，不推断未确认字段，也不主动为可选属性补默认值。
