# DataHub 模板引用与离线校验

返回产品入口：[阿里云流数据处理平台 DataHub](knowledge://clouds/aliyun/products/datahub/datahub.md)。资源依赖与命名约束见[创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/datahub-create-project-and-topic.md)；记录类型与存储配置见[主题记录类型与存储配置](knowledge://clouds/aliyun/products/datahub/datahub-topic-record-settings.md)。

本页只整理 DataHub 专属的引用与参数判断；ROS 模板的通用结构、函数用法、条件与输出规则及交付校验见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)，参数规范见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)。

## 引用写法

- 跨资源取属性优先使用已核实的 `Fn::GetAtt` 输出，可用输出清单见[创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/datahub-create-project-and-topic.md)（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)、[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。
- `Ref` 引用具体 DataHub 资源时的返回值未被官方资源文档覆盖，需要时查 `GetResourceType` 或官方文档确认，不得猜测（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)、[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。
- 任务给定的逻辑 ID、参数名与引用表达式逐字保留；`Ref`/`Fn::GetAtt` 的通用目标规则、条件与输出写法见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 参数约束与属性 schema 对齐

- 名称与枚举约束作用于属性最终取值：无论来自字面量还是参数引用，都须满足[创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/datahub-create-project-and-topic.md)页的命名与描述约束（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)、[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）及[主题记录类型与存储配置](knowledge://clouds/aliyun/products/datahub/datahub-topic-record-settings.md)页的 `RecordType` 约束。
- 名称类属性经参数传入时，建议参数约束与属性 schema 一致（长度与字符规则可用 `MinLength`/`MaxLength`/`AllowedPattern` 表达）；枚举可在参数层用 `AllowedValues` 收敛（如 `RecordType`），避免校验失败。这是参数层可选的收紧手段，不改变资源本身的约束；任务明确限定参数字段或元数据时按任务执行，不据此添加未要求的字段。
- 参数 `AssociationProperty` 须使用已确认取值（高频参考表见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)）；DataHub 名称/描述类自由文本参数在已确认表中无对应项，不得臆造取值。共享规范虽要求所有参数添加 `AssociationProperty`，但检索（`aliyun_doc_search`）仍无法确认时，省略该字段并在交付说明中如实注明，不得为满足通用规范臆造取值。

## 核对边界

- 输出取值只能使用已核实的可用输出属性；资源受 `Condition` 控制且输出引用该资源时，输出须声明相同 `Condition`（通用条件与输出规则见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)）。
- 任务对资源或输出范围的限制属于任务约束，不推广为产品全局限制；仅使用本页、专题或官方 schema 确认的资源类型与属性，未确认字段明确说明，不主动为可选属性补默认值。
- 以上均为离线核对，不等同于云端部署验证，不宣称云端创建结果。
