# 核对模板与处理查询失败

回到 [AppFlow 入口](knowledge://clouds/aliyun/products/appflow/appflow.md)。本页只列与 AppFlow 两个类型相关的核实工具、核对点与失败处理；通用模板结构、函数与条件规则见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 字段核实与工具选择

核实顺序：入口与专题的已核实结论 → `GetResourceType` 资源 schema → `aliyun_doc_search` 操作文档 → 官方资源文档原文。

- `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})`：核实必填、允许更新、约束与返回值。
- `aliyun_doc_search(keywords="<资源类型或属性>", category_id=28850)`：补操作前提与控制台侧步骤。
- `aliyun_api_doc` 只查 API 元数据（product/action/version，如 `ros`/`GetResourceType`/`2019-09-10`），不能执行业务调用；`GetResourceType` 与 `ValidateTemplate` 的实际调用要靠 `aliyun_api`。
- 环境未暴露 `aliyun_api` 时只能离线核对，并如实注明未做在线校验。
- 帮助文档与资源 schema 的展示不一致时，以 `GetResourceType` 返回的 schema 约束为准，复核后再写入；仍确认不了的写进交付说明，不擅自裁定哪一方错误。

## 写完后的离线核对（必做）

1. 模板写出后回读，可被 JSON/YAML 解析（如 python3 `json.load`）；`ROSTemplateFormatVersion` 为 `"2015-09-01"`。
2. `Resources`、`Parameters`、`Outputs` 与用户要求一致；资源类型、属性名与官方 schema 一致；每个资源显式写出 `Properties`，用户要求参数由调用方提供时不设置默认值。
3. 必填与条件必填齐全：Flow 的 `FlowName`，更新流程或创建新版本时的 `Properties.FlowId`，数据源的 `ConnectorId`。
4. 变更意图是否与「允许更新」冲突：Flow 只有 `FlowStatus`、`Parameters`、`TemplateId` 可更新，数据源只有 `RefreshOptions` 可更新。
5. 枚举与数量按对应专题逐项核对：`FlowStatus`、`RefreshOptions` 逐字使用资源 schema 的 `AllowedValues`，`LaunchFlow` 是 boolean 不是字符串，`Parameters`、`AuthConfigNames` 满足条目范围；不启用就不写，不要写空集合。
6. 逐项核对引用表达式：`Ref` 只能指已声明的资源、参数或支持的伪参数（如 `ALIYUN::StackId`）；`Fn::GetAtt` 只能指已声明资源的合法输出属性，参数与伪参数不能作为取属性的目标。两类合法目标集合不同，必须分别核对，不得混用。
7. 输出归属：`FlowId`、`WebhookAddress` 只能从 Flow 取，`AuthConfigIds`、`AuthConfigs` 只能从数据源取；输入 `Properties.FlowId` 与输出 `FlowId` 不混用。
8. 条件创建时，资源与相关输出的 `Condition` 一致。

## 命名与取值的保留

- 用户明确指定的资源逻辑 ID、参数名、输出名逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得改名、加后缀或用示例名替代；本页与专题中的占位符不是命名建议。
- 用户明确指定的表达式写法（操作数顺序、引用目标）按用户约束输出，即使知识库示例是另一种同样有效的写法。
- 用户未授权改动的既有资源与内容保留，不因本页覆盖范围而删除非目标资源。
- 只写用户要求、必填或条件必填的属性。可选能力（`FlowStatus`、`LaunchFlow`、`TemplateId`、`Template`、`Parameters`、`AuthConfigNames`、`RefreshOptions`）要能说清启用条件；用户明确要求的取值即使等于服务默认值也显式写入对应属性。
- 嵌套字段写明所属资源与完整属性路径（如 `ALIYUN::AppFlow::Flow` 的 `Properties.Parameters`），区分 Properties、配置对象与列表项；未核实的内部结构（`Template`、`Parameters`、凭证列表元素）不写进模板。

## 在线校验与能力边界

- `aliyun_api` 可用时：`aliyun_api(product="ros", action="ValidateTemplate", params={"TemplateURL": <模板文件路径>})`，`TemplateURL` 支持当前工作目录内的本地文件路径。
- 未暴露 `aliyun_api` 时只完成离线核对，并在交付说明中注明未做在线校验，不得宣称云端校验通过。
- 校验通过只说明模板层面成立，不代表资源库存、账号权限、部署结果或运行时健康已验证。

## 瞬时失败的重试与降级

- `GetResourceType` 元数据暂时不可用：短暂等待后原样重试同一调用一次；仍失败就如实报告瞬时故障，改用已核实知识继续，不得把该 API 或产品判定为不受支持，也不要反复重试。
- `aliyun_doc_search` 或校验调用出现域名解析失败（如 `[Errno -3] Temporary failure in name resolution`）：属网络瞬时故障，重试一次或降级到本地已核实知识与离线官方资料，不得因检索失败凭记忆虚构字段。
- 降级后仍确认不了的字段写进交付说明的未核实项，不要写进模板。

## 尚未核实、需要时再查的点

- `Template`、`Parameters` 的内部键值结构，以及 `Parameters` 的完整使用条件（官方说明未展开）。
- `TemplateId` 与 `Template` 的组合或互斥关系。
- 凭证 ID 写入 Flow 的具体属性路径。
- `AuthConfigs`、`AuthConfigIds` 列表元素的结构，`FlowId`、`WebhookAddress` 的类型，以及各资源 `Ref` 的返回值。
- `WebhookAddress` 的触发用法。
- `FlowName` 的长度与字符约束。
- 是否存在创建凭证的 ROS 写入型资源。
