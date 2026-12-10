# 系统运维管理 OOS（CloudOps Orchestration Service）

系统运维管理 OOS 是阿里云全面、免费的云上自动化运维平台，提供运维任务的管理与执行，典型场景包括事件驱动运维、批量操作运维、定时运维任务与跨地域运维，并可为重要运维场景提供审批与通知（[OOS 产品文档](https://help.aliyun.com/zh/oos/)）。运维动作由 OOS 运维模板定义，模板正文是 JSON 或 YAML 格式文本，其内部结构属于 OOS 自身语法，不是 ROS 属性层级。

在 ROS 中围绕这些模板有两类资源：`ALIYUN::OOS::Template` 创建并随栈管理模板，`DATASOURCE::OOS::Template` 只读查询云端已有模板。其他 OOS 资源类型未在此核实，使用前查官方 ROS 资源目录或 `GetResourceType`（补查方法见[核对 OOS 资源的官方 schema](knowledge://clouds/aliyun/products/oos/schema-verification.md)）。

## 核心选型

- **模板随栈生命周期管理**（随栈创建、更新、删除，正文由调用方提供）：用 `ALIYUN::OOS::Template`，正文写入 `Properties.Content`、名称写入 `Properties.TemplateName`。字段长度、命名限制、同名冲突开关、可选分组标签与允许更新的字段见[在 ROS 栈中创建 OOS 运维模板](knowledge://clouds/aliyun/products/oos/create-template.md)。
- **复用云端已有模板**（控制台、其他栈或调用方已创建，只需读取正文与元数据）：用只读数据源 `DATASOURCE::OOS::Template`，按名称查询，把正文与元数据暴露为输出属性，不创建、不修改模板。查询前提、版本固定、刷新策略与返回值取用见[查询并复用已有 OOS 模板](knowledge://clouds/aliyun/products/oos/query-template.md)。
- **同栈先创建再查询引用**：两类资源可组合使用，也可各自独立使用；组合时必须保证模板资源创建完成后数据源再查询。依赖写法（隐式引用或 `DependsOn`）、条件一致与创建后一致性核对见[查询专题的「同栈先创建后查询」](knowledge://clouds/aliyun/products/oos/query-template.md)。

写入前先显式决定：模板是否已存在于云端、正文由谁提供、是否容忍同名已存在（冲突开关见创建专题）、栈更新时是否需要重新查询（刷新策略见查询专题）、名称是否需长期稳定（改名限制见创建专题）。

## 关键操作判断

- 两类资源合法的 `Fn::GetAtt` 属性集不同，`Content`、`Tags` 的输入输出方向相反；取属性前对照[创建专题](knowledge://clouds/aliyun/products/oos/create-template.md)与[查询专题](knowledge://clouds/aliyun/products/oos/query-template.md)的返回值清单，不得凭返回值反推输入属性，也不得跨资源混用属性集。
- 可选属性仅在有明确需要时写入，不主动补齐可选默认值；各字段的启用条件与约束见创建、查询专题。
- 仅在特定环境创建或查询时，模板资源、数据源与相关 `Outputs` 需使用一致的 `Condition`；条件控制写法见[查询专题](knowledge://clouds/aliyun/products/oos/query-template.md)，通用语法见 [ROS Conditions 官方文档](https://help.aliyun.com/zh/ros/user-guide/conditions)。
- 离线结构与约束校验通过，不代表云端模板存在、权限足够或部署成功；这些由执行环境验证。

## 资料核对与补查

- 本库未覆盖、摘录截断或涉及版本差异的字段与返回值结构，先查官方 schema 再写入；未能确认的字段显式标注「待官方 schema 确认」，不凭字段名或 API/SDK 参数推断 ROS 属性层级与约束。`aliyun_api_doc` 与 `aliyun_doc_search` 的具体参数、ROS 类目、URL 追加 `.md` 的补查步骤与临时故障重试方法见[核对 OOS 资源的官方 schema](knowledge://clouds/aliyun/products/oos/schema-verification.md)。
- 资源定义：[ALIYUN::OOS::Template](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oos-template)、[DATASOURCE::OOS::Template](https://help.aliyun.com/zh/ros/developer-reference/datasource-oos-template)。ROS 模板通用语法（`Ref`、`Fn::GetAtt`、`DependsOn`、`Outputs`）见 [ROS 官方文档](https://help.aliyun.com/zh/ros/)。
