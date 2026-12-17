# Schema 核实与降级处理

返回 [AgentRun 产品入口](knowledge://clouds/aliyun/products/agentrun/agentrun.md)。本页处理 `ALIYUN::AgentRun::Template` 字段不全或查询工具异常时的核实路径：查阅顺序、参数元数据规则、API 与检索命令、按错误类型区分的重试与降级。产品属性的选型与约束见主入口及其专题；通用 ROS 结构、函数与校验流程见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 四步查阅顺序

1. 通用模板结构、条件部署、常用函数（`Ref` / `Fn::GetAtt` 合法目标）、Outputs 约定与校验流程以 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md) 为准；首次生成 ROS 模板或对这些约定不确定时先读它。本资源的参数类型、返回属性与引用边界已在入口「参数类型与返回值」「核心选型」给出，不必为它们通读通用页。
2. 涉及参数元数据（`AssociationProperty`、`AssociationPropertyMetadata`、`Label`、分组等）查 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)；这些键位于 `Parameters` 下对应参数定义内，不是资源 `Properties` 字段。
3. 产品归属不明查[产品导航](knowledge://clouds/aliyun/products/index.md)。
4. 仅对入口与专题未覆盖的必需字段（嵌套子字段、条件必填关系、未确认返回值、版本或地域差异）用 ROS `GetResourceType`（`ResourceType=ALIYUN::AgentRun::Template`）核实；仍无法确认时在交付说明写明未核实，不得臆造。是否跳过在线查询（含新建模板与保留字段）按主入口「查阅经济性」判定。

## 参数与输出元数据规则

- 参数和输出定义上的元数据键（`Description`、`Label`、`AssociationProperty`、`AssociationPropertyMetadata`、分组等）只按任务明确指定的字段和值填写；未指定时一律不主动添加，不为“文档完整”补 `Description`，也不为输出补 `Label`。
- 未核实的元数据键（如 `Required`）不得写成推荐键，以 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md) 与官方 schema 为准。
- 参数级 `AllowedValues` 只在任务明确给出取值限制时逐项写入并回读；资源 schema 的枚举或取值范围（如 `TemplateType` 官方取值列表）是资源属性约束，不等于任务指定的参数取值限制。任务未指定时不要把 schema 枚举加成参数白名单，也不要补加未要求的 `MinValue`/`MaxLength` 等约束。

## API 与检索命令

- 环境提供 `aliyun_api_doc` 时：`aliyun_api_doc(product="ros", action="GetResourceType", params={"ResourceType": "ALIYUN::AgentRun::Template"})`。
- 共享 Wiki 技能文档以 `aliyun_api` 指代同一查询；环境提供 `aliyun_api` 时亦可用，参数以目标 ROS API 定义为准。
- 文档检索用 `aliyun_doc_search`，ROS 类目 `category_id=28850`；也可直接用 [AgentRun 官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-agentrun-template)核对。检索结果只是入口，采用字段约束前仍需落到资源文档或 schema 查询结果。

## 重试与降级判断

按错误类型区分，不得混用：

- **schema 元数据临时不可用**：`GetResourceType` 返回 “API metadata … temporarily unavailable” 属临时故障。短暂等待后重试同一调用一次；仍失败则如实报告，改用已核实字段与用户给定约束，不得据此判定该资源或 API 不受支持。
- **DNS 失败**：`aliyun_doc_search` / `web_fetch` 报 `[Errno -3] Temporary failure in name resolution` 属环境网络不可用。换关键词重复调用不会成功，应停止重试，改用已核实字段与用户给定约束，并注明未核实项。
- **无在线校验工具**：环境不提供 `aliyun_api`、`ros_stack` 等在线校验工具，无法调用 `ValidateTemplate`。此时以离线校验（JSON 解析＋回读逐项核对）为准，不宣称做过 API 校验；离线校验的边界见主入口「关键约束」。通用校验流程见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。

降级后仍不得臆造字段：已核实字段、用户给定约束与官方链接之外的结论必须写明未核实。

## 官方来源

- `ALIYUN::AgentRun::Template` 资源文档：https://help.aliyun.com/zh/ros/developer-reference/aliyun-agentrun-template
