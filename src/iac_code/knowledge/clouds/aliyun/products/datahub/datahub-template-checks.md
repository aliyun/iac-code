# DataHub 模板引用与参数约束

返回产品入口：[阿里云流数据处理平台 DataHub](knowledge://clouds/aliyun/products/datahub/datahub.md)。资源依赖与命名约束见[创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/datahub-create-project-and-topic.md)；记录类型与存储配置见[主题记录类型与存储配置](knowledge://clouds/aliyun/products/datahub/datahub-topic-record-settings.md)。

本页只整理 DataHub 专属的引用与参数判断；ROS 模板的通用结构、函数用法、条件与输出规则见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)，参数规范见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)。

## 资源归属与输出引用

- Topic 的 `Properties.ProjectName` 必须是目标 Project 的名称。复用已有项目时可用 String 参数或字面量；同栈创建时应使用 Project 的 `ProjectName` 输出属性，这会建立对 Project 的引用依赖。只靠名称字面量且仍需固定创建顺序时，才使用 `DependsOn`（[ROS Resources 语法](https://help.aliyun.com/zh/ros/user-guide/resources)）。
- 已核实的 `Fn::GetAtt` 输出清单见[创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/datahub-create-project-and-topic.md)：Project 返回 `ProjectName`，Topic 返回 `ProjectName`、`TopicName`。输出读取资源实际返回属性，不用输入参数替代（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)、[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。
- `Ref` 引用具体 DataHub 资源时的返回值未被官方资源文档覆盖，需要时按官方文档确认，不得猜测；跨资源取属性优先使用已核实的 `Fn::GetAtt` 输出。
- 资源受 `Condition` 控制且输出引用该资源时，输出须声明相同 `Condition`；条件表达式和通用输出字段仍遵循 ROS 规则，DataHub 不因此新增可用输出属性（[ROS Outputs 语法](https://help.aliyun.com/zh/ros/user-guide/outputs)）。

## 参数约束与属性 schema 对齐

- 名称、描述与枚举约束作用于属性最终取值：无论来自字面量还是参数引用，都须满足[创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/datahub-create-project-and-topic.md)页的命名与描述约束，以及[主题记录类型与存储配置](knowledge://clouds/aliyun/products/datahub/datahub-topic-record-settings.md)页的 `RecordType` 约束。
- Project 的 `Comment` 经参数传入时，仍按解析后的最终字节数核对；空值、不足 3 字节、超过 1024 字节不合规。若用 `MinLength`/`MaxLength` 预校验，官方参数语法只将其定义为 String 输入值的最小/最大长度，未写明按字符还是字节计数，因此参数层通过不能证明字节数合规，字符数不能当作字节数（[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)、[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)）。
- 绑定逐项核对：每个参数只绑定目标资源的对应属性；Project 与 Topic 同名属性约束不同（如两者 `Comment` 的长度口径），不得把另一资源的输入约束套用到当前资源。下游取值使用资源实际返回属性，不用输入参数替代返回值。
- 名称类属性经参数传入且调用方或模板编写方允许增加校验字段时，可将参数约束与已核实属性 schema 对齐：长度用 `MinLength`/`MaxLength`，字符规则用 `AllowedPattern`，枚举用 `AllowedValues`。这是可选预校验，不改变资源本身的约束，也不能替代最终取值核对；未被明确要求时不要主动补写。
- 必填参数通过省略 `Default` 落实：创建栈时未传入值且无默认值会报错；`Required` 仅在前端显示必填标记，不影响参数校验。不要因资源属性“必填”而自动补写 `Required: true`，也不要用该字段替代属性最终取值核对（[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 参数 `AssociationProperty` 等元数据只在明确要求时按已确认取值填写；自由文本名称或描述参数无已确认取值时不得臆造。未填写的参数元数据不改变属性约束的核对结果。

## 易错边界

- 输出值必须来自官方已核实的返回属性；不能用输入参数、另一个资源的属性或未确认的 `Ref` 资源返回值替代。
- 复用项目与同栈创建的区别在 Project 是否声明为资源，不在 Topic 的产品归属规则；两种模式下 Topic 的 `Properties.ProjectName` 都必须是同一个目标项目名。
- 资源或属性范围未在官方资源文档中确认时，先核对对应资源文档；仅使用已确认的资源类型与属性，未确认字段如实说明，不主动为可选属性补默认值。
