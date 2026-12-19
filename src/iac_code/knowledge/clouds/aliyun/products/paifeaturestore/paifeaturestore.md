# PAI 特征平台（PAI-FeatureStore）

PAI 特征平台（PAI-FeatureStore）是阿里云机器学习平台 PAI 下的特征平台，统一管理机器学习特征及其底层数据源。当前覆盖的 ROS 资源是 `ALIYUN::PaiFeatureStore::Datasource`，官方用途为“创建数据源”：在已有 FeatureStore 实例与 PAI 工作空间下，把已存在的底层引擎登记为数据源，供特征平台读写该引擎中的数据；它不创建 FeatureStore 实例、PAI 工作空间或引擎本身。属性、必填项、枚举与返回属性以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paifeaturestore-datasource)为准。本页面向原生 ROS JSON 模板（`ROSTemplateFormatVersion: 2015-09-01`）的编写与离线校验，不代表云端部署已验证。

## 选型：按先后顺序过四道门槛

先定适用性再查细节：每一步得出结论后才进入下一步，不先通读完整属性表，也不用数据源字段推断创建上游的能力。

| 顺序 | 前置判断 | 结论与下一步 |
| --- | --- | --- |
| 1．判需求 | 把既有引擎注册进已有实例，还是要新建上游？ | 注册既有引擎 → 第 2 步。需要新建 FeatureStore 实例、PAI 工作空间或引擎本身（如 Hologres 实例、MaxCompute 项目）→ 本资源不覆盖，属性中没有创建上游的开关，直接第 4 步 |
| 2．核对五项必填输入 | `InstanceId`、`WorkspaceId`、`Type`、`Uri`、`DatasourceName` 是否齐备、来源是否明确？ | 两个 ID 指向既有对象、`Uri` 指向已存在且可访问的引擎 → 第 3 步。缺任一 ID 或上游存在性未确认 → 第 4 步，不靠继续读字段表补齐。`Config` 在 schema 中可选，调用方要求传入时仍须显式写入 |
| 3．固定上游与引擎类型 | `Type` 取官方 `AllowedValues`：`Hologres`、`GraphCompute`、`FeatureDB`、`MaxCompute` | 定下取值后只核实该引擎的 `Uri` 地址格式与 `Config` 定义，不逐个引擎比对；五项由调用方整体传入时按接入专题直接定稿 |
| 4．缺上游转资源目录 | 上游对象或其管理归属未确认 | 查 ROS 官方资源目录与 `GetResourceType` 确认上游资源类型与属性层级，再决定复用既有 ID 还是同栈创建；上游就绪后带着两个 ID 回第 2 步，仍不满足则不声明本资源 |

**条件分支的适用结论：** 分支只给出引擎类型或连接信息（`Uri`、`Config`），实例、工作空间与引擎是否已存在未确认时，本资源仍只做注册，该分支尚不满足声明条件——先补齐五项输入或转第 4 步，不能据此一并创建上游。每个可能成立的分支独立重跑上表并各自核算名称；条件为假的预期跳过、输出与资源同 `Condition` 及失败排查见[返回值与条件创建](knowledge://clouds/aliyun/products/paifeaturestore/datasource-outputs-and-conditions.md)。

## 查阅路径：按决策步骤直达

- **第 1–3 步与标准注册模板定稿** → [接入数据源](knowledge://clouds/aliyun/products/paifeaturestore/datasource-onboarding.md)：分支适用结论、五项输入的来源接口与命名长度约束、上游依赖与凭据处理、参数命名与逐属性 `Ref` 绑定、类型映射与 `Default`/`Required`/`NoEcho`/`AllowedValues` 取舍、可读回属性与单属性栈输出、离线校验与回读。**本页＋该专题两页即可定稿标准注册模板**（外部输入逐项绑定、条件创建、单属性栈输出）；即使资源与输出同条件、输出只读一个返回属性，仍属标准路径，不读返回值与条件、迁移专题，也不预读通用 ROS 页。
- **第 4 步与未覆盖细节** → [核实字段与校验模板](knowledge://clouds/aliyun/products/paifeaturestore/schema-verification.md)：`Config` 内部键值、所选引擎 `Uri` 地址格式、上游实例与工作空间的 ROS 资源类型这三类离线未覆盖细节的查询顺序与工具区分，工具不可用或临时故障时的取舍，多资源与点名绑定的冲突复核，云端校验。
- **复用返回 `Config`、多分支取名、条件化未创建或创建失败排查** → [返回值与条件创建](knowledge://clouds/aliyun/products/paifeaturestore/datasource-outputs-and-conditions.md)。
- **纳管既有对象、更新与迁移** → [迁移与配置更新](knowledge://clouds/aliyun/products/paifeaturestore/datasource-migration-and-updates.md)。

必填项、`Type` 枚举、长度上限、更新许可与返回属性已按官方文档核实写入本目录，直接引用，不联网重取、不重复通读字段表；同一分支的适用结论、输入来源与所选引擎记录一次，后续绑定与输出复用，标准路径各页只读一次。`Uri`、`Config` 由调用方整体传入时无需展开内部结构。仍无法确认的字段不臆造，在交付中说明未确认项。选型说明按上表顺序给出各分支适用结论，并附本页与接入、核实专题的直达入口。

## 关键约束与易错边界

- **只注册，不建上游。** `InstanceId`、`WorkspaceId` 指向的对象与 `Uri` 指向的引擎必须已存在；ID 不存在或权限不足通常在部署阶段才暴露，离线结构校验发现不了。
- **输出只读返回属性。** `Fn::GetAtt` 从返回清单取值，第一个元素是资源逻辑 ID，不能用输入参数或 `Ref` 资源自身代替返回值；清单与读写边界见[接入数据源](knowledge://clouds/aliyun/products/paifeaturestore/datasource-onboarding.md)。
- **参数层与属性层分清。** `Type` 的四个引擎值约束资源属性，不自动复制到参数 `AllowedValues`；外部必填输入省略 `Default`。判定规则见[接入数据源](knowledge://clouds/aliyun/products/paifeaturestore/datasource-onboarding.md)。
- **连接配置可能含凭据。** `Config` 敏感内容不明文写入模板正文、参数默认值或栈输出，处理方式见[接入数据源](knowledge://clouds/aliyun/products/paifeaturestore/datasource-onboarding.md)。
- **改配或迁移先分清更新边界。** `InstanceId`、`Type`、`WorkspaceId` 不允许随栈更新，须规划新建数据源，见[迁移与配置更新](knowledge://clouds/aliyun/products/paifeaturestore/datasource-migration-and-updates.md)。
- **条件分支逐一核算名称。** 拼接前限定字符集并预留 63 字符预算，拟同名先核实，不默认自动去重，见[返回值与条件创建](knowledge://clouds/aliyun/products/paifeaturestore/datasource-outputs-and-conditions.md)。

## 共享指引

- [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)：ROS 原生模板通用写法（条件部署、常用函数、Outputs 规范）。
- [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)：参数定义与元数据规范。
- [index.md](knowledge://clouds/aliyun/products/index.md)：产品与专题目录。

通用页仅在专题未覆盖的通用语法需要时查阅；本产品的条件创建、参数绑定与输出规则已在专题给出，标准模板不必预读。
