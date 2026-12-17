# 创建与复用 DataHub 项目和主题

返回产品入口：[阿里云流数据处理平台 DataHub](knowledge://clouds/aliyun/products/datahub/datahub.md)。记录类型与存储配置见[主题记录类型与存储配置](knowledge://clouds/aliyun/products/datahub/datahub-topic-record-settings.md)；参数绑定与输出引用见[DataHub 模板引用与参数约束](knowledge://clouds/aliyun/products/datahub/datahub-template-checks.md)。

## 资源关系与依赖

- `ALIYUN::DATAHUB::Project` 是用于创建数据总线项目的顶层容器资源，可独立创建；`ProjectName` 与 `Comment` 均必填且官方标记为不可更新，应在首次创建前确定（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)）。
- `ALIYUN::DATAHUB::Topic` 必须归属某个 Project，通过 `Properties.ProjectName` 指定所属项目名称，取值须与目标项目的 `ProjectName` 完全一致；目标项目名自身按 Project 的命名规则生效（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。
- 所属项目既可以在同一模板中创建，也可以是已存在的项目（名称由参数或字面量传入）；“必须同模板创建 Project”不是产品限制，两种做法都合法。
- 地域：Project 资源文档列明可创建数据总线项目的地域；常见示例包括中国（杭州）、上海、北京、张家口、深圳，以及新加坡、马来西亚（吉隆坡）、德国（法兰克福）。示例不是部署白名单，跨地域部署前先按官方当前清单核对（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)）。

## 复用已有项目还是同栈创建

- **复用已有项目**：项目已存在或名称由调用方提供时，Topic 的 `ProjectName` 直接引用 String 参数（`{"Ref": "<参数名>"}`）或传符合约束的名称字面量，模板中无需声明 Project 资源。
- **同栈创建**：Topic 的 `Properties.ProjectName` 写为 `{"Fn::GetAtt": ["<Project逻辑ID>", "ProjectName"]}`，引用 Project 的输出属性即自动建立隐式依赖，ROS 先创建被引用资源，无需再写 `DependsOn`。
- 无属性引用但仍需保证创建顺序时，在 Topic 资源上用 `"DependsOn": "<Project逻辑ID>"` 显式声明。

## 新建 Project 的配置约束

以下约束作用于属性最终取值：无论字面量还是参数引用，都以解析后的最终取值判定；参数层如何对齐这些约束见[DataHub 模板引用与参数约束](knowledge://clouds/aliyun/products/datahub/datahub-template-checks.md)。

- `ProjectName` 必填且不可更新：长度为 3～32 个字符，以小写英文字母开头，可包含数字、英文字母（区分大小写）和下划线 `_`（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)）。
- `Comment` 必填且不可更新：长度为 3～1024 个字节；该约束只适用于 Project 的描述，不推广到 Topic（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)）。
- 其余属性以官方资源文档为准；未列出的字段不推断为可选或无约束。

### Project 描述的判定口径

- 判定对象是解析后的最终字符串：字面量按其字面值，`Ref` 参数按调用方最终传入值。属性必填，最终值为空字符串时不合规。
- 计量单位是字节，不是字符。不足 3 字节（例如 2 字节）不合规，3 字节与 1024 字节是合规边界，超过 1024 字节不合规；含多字节字符时字节数大于字符数，1024 个字符不必然合规（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)）。
- 把 `Comment` 做成参数时，参数名、默认值或参数声明都不能替代对最终字节数的核对，也不得设置会放行空描述或不足 3 字节的默认值；参数层校验与最终核对的关系见[DataHub 模板引用与参数约束](knowledge://clouds/aliyun/products/datahub/datahub-template-checks.md)。
- 官方资源正文写明 3～1024 字节；资源 schema 摘要只显示上限 1024 时，该摘要是不完整证据，不能据此恢复“官方无最小长度”的旧结论。

## Topic 的命名与描述

- Topic 的 `ProjectName` 必填，取值须与目标项目的 `ProjectName` 完全一致；该值是目标项目名，按 Project 的 3～32 个字符命名口径核对（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。
- `TopicName` 必填：长度为 3～64 个字符，以英文字母开头，仅允许英文字母、数字、下划线 `_`（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。
- Topic 的 `Comment` 必填；给定官方摘录未列出长度约束，未列出不等于无约束，使用前按官方当前资源文档核对。不得把 Project 的 3～1024 字节规则或 1024 上限套用到 Topic 的描述属性或其传入参数。
- 其余属性以官方资源文档为准；未列出的字段不推断为可选或无约束。

## 可用输出

`Fn::GetAtt` 可取的输出属性：Project 为 `ProjectName`（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)）；Topic 为 `ProjectName`、`TopicName`（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。跨资源取属性与输出取值优先使用这些已核实的输出；`Ref`/`Fn::GetAtt` 的 DataHub 专属边界见[DataHub 模板引用与参数约束](knowledge://clouds/aliyun/products/datahub/datahub-template-checks.md)。
