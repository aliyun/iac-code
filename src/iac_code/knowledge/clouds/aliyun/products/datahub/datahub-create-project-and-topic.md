# 创建与复用 DataHub 项目和主题

返回产品入口：[阿里云流数据处理平台 DataHub](knowledge://clouds/aliyun/products/datahub/datahub.md)。记录类型与存储配置见[主题记录类型与存储配置](knowledge://clouds/aliyun/products/datahub/datahub-topic-record-settings.md)；参数绑定与输出引用见[DataHub 模板引用与参数约束](knowledge://clouds/aliyun/products/datahub/datahub-template-checks.md)；主题名迁移比对与大小写规则见[迁移与参数化 DataHub 主题名](knowledge://clouds/aliyun/products/datahub/datahub-topic-name-migration.md)。

## 资源关系与依赖

- `ALIYUN::DATAHUB::Project` 是用于创建数据总线项目的顶层容器资源，可独立创建；`ProjectName` 与 `Comment` 均必填且官方标记为不可更新，应在首次创建前确定（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)）。
- `ALIYUN::DATAHUB::Topic` 必须归属某个 Project，通过 `Properties.ProjectName` 指定所属项目名称，取值须与目标项目的 `ProjectName` 完全一致；目标项目名自身按 Project 的命名规则生效（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。
- 所属项目既可以在同一模板中创建，也可以是已存在的项目（名称由参数或字面量传入）；“必须同模板创建 Project”不是产品限制，两种做法都合法。
- 地域：Project 与 Topic 资源文档均列明可创建地域；常见示例包括中国（杭州）、上海、北京、张家口、深圳，以及新加坡、马来西亚（吉隆坡）、德国（法兰克福）。示例不是部署白名单，跨地域部署前先按官方当前清单核对（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)、[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。

## 必填与可选属性（已核实）

以下清单按官方资源正文核实，可直接用于补齐必填属性；官方正文与资源 schema 摘要都未列出的属性不推断存在或可选。

- `ALIYUN::DATAHUB::Project`：官方列出的属性只有 `ProjectName` 与 `Comment`，两者均必填且不可更新，没有已核实的可选属性（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)）。
- `ALIYUN::DATAHUB::Topic`：必填属性为 `ProjectName`、`TopicName`、`Comment`、`RecordType`，四项都要出现在 `Properties` 中，缺一项即与资源定义不符；`Lifecycle`、`ShardCount` 为可选整数属性；`RecordSchema` 是条件项，`RecordType=TUPLE` 时必须给出、`BLOB` 时不传（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。
- 必填性不因取值来源改变：经参数传入的必填属性仍须逐项绑定并出现在 `Properties` 中。各属性的取值、计长单位、配对与最小值口径见[主题记录类型与存储配置](knowledge://clouds/aliyun/products/datahub/datahub-topic-record-settings.md)与下文命名/描述小节，参数绑定口径见[DataHub 模板引用与参数约束](knowledge://clouds/aliyun/products/datahub/datahub-template-checks.md)。

## 复用已有项目还是同栈创建

- **复用已有项目**：项目已存在或名称由调用方提供时，Topic 的 `ProjectName` 直接引用 String 参数（`{"Ref": "<参数名>"}`）或传符合约束的名称字面量，模板中无需声明 Project 资源。
- **同栈创建**：Topic 的 `Properties.ProjectName` 写为 `{"Fn::GetAtt": ["<Project逻辑ID>", "ProjectName"]}`，引用 Project 的输出属性即自动建立隐式依赖，ROS 先创建被引用资源，无需再写 `DependsOn`。
- 无属性引用但仍需保证创建顺序时，在 Topic 资源上用 `"DependsOn": "<Project逻辑ID>"` 显式声明。

## Project 的命名与描述约束

以下约束作用于属性最终取值：字面量按其字面值，`Ref` 参数按调用方最终传入值；参数名、默认值或参数声明都不能替代最终值核对。参数层如何对齐这些约束见[DataHub 模板引用与参数约束](knowledge://clouds/aliyun/products/datahub/datahub-template-checks.md)。

- `ProjectName` 必填且不可更新：长度为 3～32 个字符，以小写英文字母开头，可包含数字、英文字母（区分大小写）和下划线 `_`（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)）。
- `Comment` 必填且不可更新：长度为 3～1024 个字节，计量单位是字节而非字符。最终值为空字符串不合规；不足 3 字节（例如 2 字节）不合规，3 字节与 1024 字节是合规边界，超过 1024 字节不合规；含多字节字符时字节数大于字符数，1024 个字符不必然合规。做成参数时不得设置会放行空描述或不足 3 字节的默认值（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)）。
- 该字节口径只适用于 Project 的 `Comment`，不推广到 Topic。
- 官方资源正文写明 3～1024 字节；资源 schema 摘要只显示上限 1024 时，该摘要是不完整证据，不能据此恢复“官方无最小长度”的旧结论。
- 其余属性以官方资源文档为准；未列出的字段不推断为可选或无约束。

## Topic 的归属与描述

- Topic 的 `ProjectName` 必填，取值须与目标项目的 `ProjectName` 完全一致；该值是目标项目名，按 Project 的 3～32 个字符、小写首字母命名口径核对（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。
- `TopicName` 必填且不可更新，按主题自身命名规则核对（首字母可大写、英文字母区分大小写，与项目名“小写首字母”规则不同）；完整规则、大小写比对与迁移/参数化的最终值判定见[迁移与参数化 DataHub 主题名](knowledge://clouds/aliyun/products/datahub/datahub-topic-name-migration.md)（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。
- Topic 的 `Comment` 必填且不可更新：官方 Topic 正文列明长度为 3～1024 个字符，按字符计；Project 的 `Comment` 按 3～1024 字节计。两者数值范围相同但计量单位不同，不得把 Project 的字节口径套用到 Topic 的描述属性或其传入参数，也不得反向套用（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)、[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)）。
- 官方属性表对 Topic 列出的全部属性（含 `RecordType`、`RecordSchema`、`Lifecycle`、`ShardCount`）均标记“允许更新：否”；迁移既有主题或调整配置时按新建/重建规划，不预期原地更新，见[迁移与参数化 DataHub 主题名](knowledge://clouds/aliyun/products/datahub/datahub-topic-name-migration.md)（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。
- 其余属性以官方资源文档为准；未列出的字段不推断为可选或无约束。

## 可用输出

`Fn::GetAtt` 可取的输出属性：Project 为 `ProjectName`（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)）；Topic 为 `ProjectName`、`TopicName`（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。跨资源取属性与输出取值优先使用这些已核实的输出；`Ref`/`Fn::GetAtt` 的 DataHub 专属边界见[DataHub 模板引用与参数约束](knowledge://clouds/aliyun/products/datahub/datahub-template-checks.md)。
