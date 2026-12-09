# 阿里云流数据处理平台 DataHub

DataHub 是阿里云的流式数据（Streaming Data）处理平台，提供流式数据的发布（Publish）、订阅（Subscribe）与分发能力，用于构建基于流式数据的实时分析和应用（[产品概述](https://help.aliyun.com/zh/datahub/product-overview/what-is-datahub)、[产品文档首页](https://help.aliyun.com/zh/datahub/)）。本页是在 ROS 原生模板中设计与离线校验 DataHub 资源的入口，覆盖 `ALIYUN::DATAHUB::Project` 与 `ALIYUN::DATAHUB::Topic`，不表示 DataHub 仅有这两类资源；离线判断不表示库存、权限、部署或运行时健康已验证。

## 资源模型与核心选型

- `ALIYUN::DATAHUB::Project`：项目，顶层容器资源，可独立创建（[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)）。
- `ALIYUN::DATAHUB::Topic`：主题，数据的发布与订阅单元，必须归属于某个项目，通过 `Properties.ProjectName` 指定所属项目（[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。

设计时先做两个选择：

1. **项目从哪来**：复用已有项目时无需声明 Project 资源，“必须同模板创建 Project”不是产品限制；同栈创建时用属性引用建立创建顺序。两种做法的取舍、依赖写法与传参、输出引用决策见[创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/create-project-topic.md)。
2. **主题存什么数据**：结构化数据选 `TUPLE`，非结构化数据选 `BLOB`，该选择决定 `RecordSchema` 的有无。选型判断、`RecordSchema` 配套条件与 `Lifecycle`/`ShardCount` 的按需启用见[选择 DataHub 记录类型与存储配置](knowledge://clouds/aliyun/products/datahub/select-record-type.md)。

## 会改变设计的关键约束

以下取自官方资源定义与 `GetResourceType` 属性摘要（[Project](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)、[Topic](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）：

- 必填属性：Project 为 `ProjectName`、`Comment`；Topic 为 `ProjectName`、`TopicName`、`RecordType`、`Comment`，必填属性不得省略。`RecordSchema` 的配套条件随 `RecordType` 变化，见记录类型专题。
- 命名：`ProjectName` 长度 3–32、`TopicName` 长度 3–64，均以字母开头，仅允许字母、数字、下划线 `_`；Topic 的 `ProjectName` 须与目标项目名一致并满足项目命名约束。约束作用于属性最终取值，经参数引用传入同样生效。
- `Comment` 均为必填，但上限按资源区分：Project 的 `Comment` 不超过 1024；Topic 的 `Comment` 官方摘要未给出长度约束，不得把 1024 套用到 Topic 的描述或其传入参数。
- `RecordType` 取值仅 `TUPLE`（结构化）/`BLOB`（非结构化），此为 schema `AllowedValues` 的完整枚举。
- `Fn::GetAtt` 可用输出：Project 为 `ProjectName`；Topic 为 `ProjectName`、`TopicName`，不得推广到其他 DataHub 资源类型。`Ref` 对这两类资源的返回值未被现有证据覆盖，需要时查 schema，不得猜测。

## 查询入口与导航

1. 生成模板前先读共享 Wiki [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)（ROS 原生模板实践与常用函数）；参数规范（AssociationProperty、Label、分组）见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)；产品归属不明时查[产品导航 index.md](knowledge://clouds/aliyun/products/index.md)。
2. 本页与专题未覆盖、存疑或有版本差异的字段：调用 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<完整资源类型>"})` 查官方 schema；文档检索用 `aliyun_doc_search`（ROS 传 `category_id=28850`）。无法确认时如实说明并标注未核实项，不得凭字段名或 API/SDK 参数推断 ROS 层级，也不得以未经核实的记忆值替代官方约束；摘要中被截断的描述或枚举须查官方完整定义，不把摘录当完整枚举或校验白名单。
3. 元数据查询的瞬时失败不代表 API 不受支持或资源类型不存在；此时退回本页已核实约束继续编写，并如实标注未核实项。
