# 系统运维管理 OOS（CloudOps Orchestration Service）

系统运维管理 OOS 是阿里云全面、免费的云上自动化运维平台，提供运维任务的管理与执行，典型场景包括事件驱动运维、批量操作运维、定时运维任务与跨地域运维，并可为重要运维场景提供审批与通知（[OOS 产品文档](https://help.aliyun.com/zh/oos/)）。运维动作由 OOS 运维模板定义，模板正文是 JSON 或 YAML 格式文本，内部结构属于 OOS 自身语法。在 ROS 中围绕这些模板有两类资源：`ALIYUN::OOS::Template`（创建并随栈管理）与 `DATASOURCE::OOS::Template`（只读查询已有模板）。其他 OOS 资源类型未在此核实，使用前查官方 ROS 资源目录或 `GetResourceType`。

## 核心选型

- **模板随栈生命周期管理**（随栈创建、更新、删除，正文由调用方提供）：用 `ALIYUN::OOS::Template`，正文写入 `Properties.Content`。命名规则、同名冲突、更新行为及创建失败排查见[在 ROS 栈中创建 OOS 运维模板](knowledge://clouds/aliyun/products/oos/create-template.md)。
- **复用云端已有模板**（控制台、其他栈或调用方已创建，只需读取正文与元数据）：用只读数据源 `DATASOURCE::OOS::Template`，按名称查询，不创建、不修改模板。版本固定、刷新策略与返回值见[查询并复用已有 OOS 模板](knowledge://clouds/aliyun/products/oos/query-template.md)。
- **同栈先创建再查询引用**：两类资源组合（也可各自独立使用），必须保证创建完成后再查询——数据源的 `TemplateName` 经 `Fn::GetAtt` 引用创建资源返回值形成隐式依赖，或显式 `DependsOn`。依赖写法与创建后一致性核对见[查询专题的「同栈先创建后查询」](knowledge://clouds/aliyun/products/oos/query-template.md)。

写入前先显式决定：模板是否已存在于云端、正文由谁提供、是否容忍同名已存在、栈更新时是否需要重新查询（数据源默认不刷新）、名称是否需长期稳定（创建资源的 `TemplateName` 不允许更新）。

## 关键约束速览

- 必填输入：创建资源的 `Content`（JSON/YAML 文本，最大 64 KB）与 `TemplateName`（最多 200 字符，有字符集与保留前缀限制）；数据源的 `TemplateName`，且查询目标必须已存在于云端。
- `IgnoreExisting` 为 `False` 时执行唯一性检查，同名模板已存在会报错；`True` 遇到同名模板会跳过创建，栈成功不等于本栈新建。创建失败须先定位名称、正文或引用问题，再按资源状态与属性可更新性选择继续创建、原地修复或替换；决策与云端核验见[创建专题的「创建失败排查与修复」](knowledge://clouds/aliyun/products/oos/create-template.md#创建失败排查与修复)。
- 两类资源合法的 `Fn::GetAtt` 属性集不同：`TemplateName` 仅在创建资源返回值中，`Content` 仅在数据源返回值中，`TemplateId` 两者均有；完整清单与易错点见两个专题。
- 可选属性（`IgnoreExisting`、`ResourceGroupId`、`Tags`、`RefreshOptions`、`TemplateVersion`）仅在有明确需要时写入，不主动补齐可选默认值。
- 仅在特定环境创建或查询时，模板资源、数据源与相关 `Outputs` 使用一致的 `Condition`；条件为假时资源不创建、输出不产生（[ROS Conditions 官方文档](https://help.aliyun.com/zh/ros/user-guide/conditions)）。
- 离线结构校验通过不代表云端模板存在、权限足够或部署成功；这些由执行环境验证。

## 资料查询入口

- 本库未覆盖、摘录截断或涉及版本差异的字段与返回值结构，用 `aliyun_api_doc`（product `ros`，action `GetResourceType`）查询目标资源类型的官方 schema，`aliyun_doc_search`（ROS 类目 `category_id=28850`）辅助定位文档；未能确认的字段显式标注「待官方 schema 确认」，不凭字段名或 API/SDK 参数推断 ROS 属性层级与约束。
- help.aliyun.com 文档页 URL 追加 `.md` 可取完整 Markdown 原文；网页渲染的属性表可能丢行或错标必填与允许更新，冲突时以 `.md` 原文或 `GetResourceType` 为准。
- 资源定义：[ALIYUN::OOS::Template](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oos-template)、[DATASOURCE::OOS::Template](https://help.aliyun.com/zh/ros/developer-reference/datasource-oos-template)。ROS 模板通用语法（`Ref`、`Fn::GetAtt`、`DependsOn`、`Outputs`）见 [ROS 官方文档](https://help.aliyun.com/zh/ros/)。
