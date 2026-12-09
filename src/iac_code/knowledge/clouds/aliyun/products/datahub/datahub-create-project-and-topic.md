# 创建与复用 DataHub 项目和主题

返回产品入口：[阿里云流数据处理平台 DataHub](knowledge://clouds/aliyun/products/datahub/datahub.md)。记录类型与存储配置见[主题记录类型与存储配置](knowledge://clouds/aliyun/products/datahub/datahub-topic-record-settings.md)；引用写法与交付核对见[DataHub 模板引用与离线校验](knowledge://clouds/aliyun/products/datahub/datahub-template-checks.md)。

## 资源关系与依赖

- `ALIYUN::DATAHUB::Project` 是顶层容器资源，可独立创建（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)）。
- `ALIYUN::DATAHUB::Topic` 必须归属某个 Project，通过 `Properties.ProjectName` 指定所属项目名称，取值须与目标项目的 `ProjectName` 一致并满足同一命名约束（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。
- 所属项目既可以在同一模板中创建，也可以是已存在的项目（名称由参数或字面量传入）；“必须同模板创建 Project”不是产品限制，两种做法都合法。

## 复用已有项目还是同栈创建

- **复用已有项目**：项目已存在或名称由调用方提供时，Topic 的 `ProjectName` 直接引用 String 参数（`{"Ref": "<参数名>"}`）或传符合约束的名称字面量，模板中无需声明 Project 资源。
- **同栈创建**：Topic 的 `Properties.ProjectName` 写为 `{"Fn::GetAtt": ["<Project逻辑ID>", "ProjectName"]}`，引用 Project 的输出属性即自动建立隐式依赖，ROS 先创建被引用资源，无需再写 `DependsOn`。
- 无属性引用但仍需保证创建顺序时，在 Topic 资源上用 `"DependsOn": "<Project逻辑ID>"` 显式声明。

## 命名与描述约束

以下约束作用于属性最终取值：无论来自字面量还是参数引用都须满足；参数层如何对齐这些约束见[DataHub 模板引用与离线校验](knowledge://clouds/aliyun/products/datahub/datahub-template-checks.md)。

- `ProjectName`（两种资源同名属性）必填：长度 3–32，以字母开头，仅允许字母、数字、下划线 `_`（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)、[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。
- `TopicName` 必填：长度 3–64，以字母开头，仅允许字母、数字、下划线 `_`（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。
- Project 的 `Comment` 必填，官方仅给出长度上限 1024，未设最小长度；不得把名称类属性的最小长度 3 套用到 `Comment` 或其传入参数（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)）；Topic 的 `Comment` 必填，官方资源文档未列出长度约束，不得把 1024 上限套用到 Topic 的描述属性或其传入参数（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。
- 其余属性及不同部署模式下的条件必填项，按对应资源文档或 `GetResourceType` 逐项核对。

## 可用输出

`Fn::GetAtt` 可取的输出属性：Project 为 `ProjectName`（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)）；Topic 为 `ProjectName`、`TopicName`（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。跨资源取属性与输出取值优先使用这些已核实的输出；`Ref`/`Fn::GetAtt` 的合法目标规则见[DataHub 模板引用与离线校验](knowledge://clouds/aliyun/products/datahub/datahub-template-checks.md)。
