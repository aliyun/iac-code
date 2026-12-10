# Schema 核实与降级处理

返回 [AgentRun 产品入口](knowledge://clouds/aliyun/products/agentrun/agentrun.md)。本页处理 `ALIYUN::AgentRun::Template` 字段不全或查询工具异常时的核实路径：四步查阅顺序、参数元数据规则、API 与检索命令，以及按错误类型区分的重试与降级。产品属性本身的选型与约束见主入口及其专题；通用 ROS 模板结构、函数与校验流程见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 四步查阅顺序

1. 生成任何 ROS 模板前，先读 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)：模板结构、条件部署、常用函数（`Ref` / `Fn::GetAtt` 的合法目标）、Outputs 约定与校验流程。
2. 涉及参数元数据（`AssociationProperty`、`AssociationPropertyMetadata`、`Label`、分组等）时查 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)；这些键位于 `Parameters` 下对应参数的定义内，不是资源 `Properties` 的字段。
3. 产品归属不明时查[产品导航](knowledge://clouds/aliyun/products/index.md)。
4. 主入口与专题未覆盖但任务必需的字段（嵌套子字段、条件必填关系、未确认返回值、版本或地域差异），用 ROS `GetResourceType`（`ResourceType=ALIYUN::AgentRun::Template`）核实；仍无法确认时，在交付说明中写明该字段未核实，不得臆造。

## 参数元数据规则

- `AssociationProperty`、`AssociationPropertyMetadata`、`Label` 与分组只按任务明确指定的字段和值填写；未指定时不主动添加。
- 未核实的元数据键（如 `Required`）不得写成推荐键，以 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md) 与官方 schema 为准。

## API 与检索命令

- 环境提供 `aliyun_api_doc` 时：`aliyun_api_doc(product="ros", action="GetResourceType", params={"ResourceType": "ALIYUN::AgentRun::Template"})`。
- 共享 Wiki 技能文档以 `aliyun_api` 指代同一查询；环境提供 `aliyun_api` 时亦可用，参数仍以目标 ROS API 定义为准。
- 文档检索用 `aliyun_doc_search`，ROS 类目使用 `category_id=28850`；也可直接使用 [AgentRun 官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-agentrun-template)核对。检索结果只是入口，采用字段约束前仍需落到资源文档或 schema 查询结果。

## 重试与降级判断

按错误类型区分，不得混用：

- **schema 元数据临时不可用**：`GetResourceType` 返回 “API metadata … temporarily unavailable” 属临时故障。短暂等待后重试同一调用一次；仍失败则如实报告临时失败，改用已核实字段与用户给定约束，不得据此判定该资源或 API 不受支持。
- **DNS 失败**：`aliyun_doc_search` / `web_fetch` 报 `[Errno -3] Temporary failure in name resolution` 属环境网络不可用。换关键词重复调用不会成功，应停止重试，改用已核实字段与用户给定约束，并注明未核实项。
- **无在线校验工具**：环境不提供 `aliyun_api`、`ros_stack` 等在线校验工具，无法调用 `ValidateTemplate`。此时以离线校验（JSON 解析＋回读逐项核对）为准，不宣称做过 API 校验；离线核对通过也不代表库存、权限、可部署性或运行时健康已验证。通用 ROS 校验流程见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 易错边界

- 三类错误的处理互不通用：临时故障仅重试同一调用一次，DNS 故障停止重试并降级，无在线校验工具时直接按离线校验处理。
- 降级后仍不得臆造字段：已核实字段、用户给定约束与官方链接之外的结论必须写明未核实。

## 官方来源

- `ALIYUN::AgentRun::Template` 资源文档：https://help.aliyun.com/zh/ros/developer-reference/aliyun-agentrun-template
