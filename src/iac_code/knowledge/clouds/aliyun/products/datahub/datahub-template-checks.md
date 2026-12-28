# DataHub 模板引用与参数约束

通用条件、函数和输出见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)，参数规范见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)。

## 输出与条件的边界

- 创建资源和只读查询分别核对返回属性。资源 `Ref` 的返回值未明确，需另查官方文档（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)、[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。
- 条件表达式和通用输出字段仍遵循 ROS 规则，DataHub 不因资源受 `Condition` 控制而新增可用输出属性（[ROS Outputs 语法](https://help.aliyun.com/zh/ros/user-guide/outputs)）。
- 模板可能同时声明语义相反的条件（满足即启用、满足即暂停），迁移时按入口口径选中与业务启用时机一致的既有条件，资源与引用它的输出改用同一条件，不沿用草稿中语义相反的绑定（[ROS Resources 语法](https://help.aliyun.com/zh/ros/user-guide/resources)、[ROS Outputs 语法](https://help.aliyun.com/zh/ros/user-guide/outputs)）。

## 参数约束与属性 schema 对齐

- 按调用方指定的参数名和绑定逐项核对资源属性。改绑后验证最终取值和下游引用。Project 与 Topic 的 `Comment` 计量单位不同，`ProjectName` 与 `TopicName` 的首字母规则也不同。
- 调用方明确要求某属性经参数传入时，保留该参数与资源属性的 `Ref` 绑定；即使允许取值被收敛到单一值，也用参数 `AllowedValues` 表达限制，不改为字面量硬编码或删除参数（[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- Project 的 `Comment` 经参数传入时仍按解析后的最终字节数核对（口径见[创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/datahub-create-project-and-topic.md)）。若用 `MinLength`/`MaxLength` 预校验，官方参数语法只将其定义为 String 输入值的最小/最大长度，未写明按字符还是字节计数，因此参数层通过不能证明字节数合规，字符数不能当作字节数（[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)、[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)）。
- `TopicName` 参数化与迁移比对按解析后的最终值逐字符校验，英文字母区分大小写，不得大小写归一化，也不得套用项目名的小写首字母模式；判定口径与可选预校验见[迁移与参数化 DataHub 主题名](knowledge://clouds/aliyun/products/datahub/datahub-topic-name-migration.md)。
- 必填参数通过省略 `Default` 落实：创建栈时未传入值且无默认值会报错；`Required` 仅在前端显示必填标记，不影响参数校验。不要因资源属性“必填”而自动补写 `Required: true`，也不要用该字段替代属性最终取值核对（[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 参数 `AssociationProperty` 等元数据只在明确要求时按已确认取值填写；自由文本名称或描述参数无已确认取值时不得臆造。未填写的参数元数据不改变属性约束的核对结果。
- 字段取舍以调用方要求为准：调用方限定只使用要求字段时，仍保留 ROS 必需的 `ROSTemplateFormatVersion`（当前 `2015-09-01`）和调用方要求的 `Parameters`、`Resources`、`Outputs`；模板级与参数级 `Description` 均为可选，未被要求就不写入，参数定义只保留被要求的 `Type` 及 `AllowedValues`、`NoEcho` 等约束字段（[ROS 模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure)、[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。这与上文不主动补写 `Required`、关联元数据、可选预校验同口径。

## 易错边界

- 类型名产品段全大写，写作 `ALIYUN::DATAHUB::Project`、`ALIYUN::DATAHUB::Topic`，与官方资源文档标题一致；文档 URL 中的小写 `datahub` 只是路径写法，不构成另一种类型写法。
- 以资源正文为准，schema 摘要未列出或查询失败时保留已确认的约束（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)、[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。未确认字段另查对应资源，不推断可选项或默认值。
