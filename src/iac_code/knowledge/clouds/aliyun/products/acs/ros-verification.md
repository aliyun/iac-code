# ACS 资源的 ROS 引用与字段核实

本页说明 ACS 模板中引用、依赖与条件怎么写，以及字段未确认时按什么顺序核实。资源依据：[ALIYUN::ACS::Cluster](https://help.aliyun.com/zh/ros/developer-reference/aliyun-acs-cluster)、[ALIYUN::ACS::ApplicationPod](https://help.aliyun.com/zh/ros/developer-reference/aliyun-acs-applicationpod)。

## 引用、输出与依赖

- `Ref` 的合法目标：已声明的参数、已声明的资源、支持的 ROS 伪参数（以 ROS 官方文档为准）。
- `Fn::GetAtt` 的合法目标：仅已声明资源的合法属性，且属性须在该资源的官方输出清单内；参数与伪参数不能作为被取属性的目标。两个运算符的目标规则不同，不得合并套用。最短片段：`{"Fn::GetAtt": ["<集群逻辑ID>", "TaskId"]}`。
- 创建顺序用资源级 `DependsOn`（与 `Type`、`Properties` 平级，值为其他资源逻辑 ID 或其列表）；属性引用会形成隐式依赖，只有业务确实需要先后顺序时才显式声明。
- 通过 `Ref` 引用参数时，参数 `Type` 与属性类型一致（如布尔属性对应 Boolean 参数）；枚举值逐字匹配，具体属性类型见对应专题。
- 按参数取值控制资源或输出是否生效时，在 `Conditions` 中用 `Fn::Equals` 定义条件（第一操作数引用参数，第二操作数为目标取值），并在资源与相关 `Outputs` 上声明对应 `Condition`。最短片段：

```json
{"Conditions": {"<条件名>": {"Fn::Equals": [{"Ref": "<参数逻辑ID>"}, "<允许取值>"]}}}
```

## 最小属性原则

- 仅补充必填、条件必填或用户明确要求的属性；可选默认值（如 `DeletionProtection`、GPU 字段、`Replicas`）不主动补齐，启用条件满足后才使用。
- 参数级可选元数据（`AssociationProperty`、`Label`）与模板级 `Metadata` 同理：非用户要求不添加。`AssociationProperty` 与参数 `Type` 是不同字段，不得混用；其合法取值与 `Label`、`Metadata` 的结构未经 ROS 官方文档确认不得凭记忆填写。
- 写入本页与专题未列出的嵌套字段前，先查目标资源 schema，确认属性所属的配置对象或列表项。

## 字段核实顺序与临时失败

1. 先读主入口与专题已核实的摘要，再决定是否需要外部查询。
2. 任务必需但未确认的字段、版本差异或完整枚举，按顺序查询：① `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})`——ROS 资源类型为全局资源，任意地域查询结果相同，无需遍历地域；② 语义补充用 `aliyun_doc_search`（ROS 传 `category_id=28850`）；③ 仍不足时用 `web_fetch` 获取官方完整文档。
3. 遇到 “API metadata … temporarily unavailable” 或 DNS 解析失败（如 `[Errno -3] Temporary failure in name resolution`）等临时错误：短暂等待后原样重试同一调用一次；仍失败则如实报告临时故障，改以已核实摘要继续，并显式标注未确认项。不得把临时失败判定为 API 不受支持，也不得用其他产品的 schema 记忆填补空缺。
4. 网络不可用、环境未提供查询工具或无法确认 schema 时：仅依据已核实的离线知识交付，明确列出未确认项，不臆造属性名、枚举值、输出项或部署能力。离线校验通过不代表部署、权限或运行时健康已验证。
