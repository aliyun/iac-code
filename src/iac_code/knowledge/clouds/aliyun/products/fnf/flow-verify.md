# 字段查证与模板校验（FnF）

## 何时采用

- 需要确认主入口与专题未覆盖的字段，或校验含 FnF 资源的模板结构时。

## 查询顺序

1. 先查主入口、专题与离线官方 schema 摘要。
2. 未覆盖字段调用 ROS `GetResourceType`（如 `ResourceType=ALIYUN::FNF::Flow`）取实时属性定义。
3. 再检索官方资源文档与 FnF 产品文档。

仍无法确认时，在交付说明中如实标注缺口，不虚构参数值或部署结论。摘录或样例只给出部分取值时视为常见示例，不当作完整枚举或校验白名单。

## 未覆盖项与查询入口

以下细节官方文档与摘要未完整给出，涉及时按上述顺序查询，不据摘录推断：

- `ExecutionMode` 的默认值与 `Express`/`Standard` 两种模式的能力差异：查 `GetResourceType` 与 FnF 产品文档（资源文档仅给出模式名称与枚举）。
- `ExternalStorageLocation` 的取值格式及与 `ExecutionMode` 的组合约束：查 `GetResourceType`。
- FDL 常见示例之外的步骤语法细节：查 [FDL 基本知识文档](https://help.aliyun.com/zh/document_detail/122492.html)与 FnF 官方 FDL 文档。
- `RoleArn` 对应角色的信任策略与授权细节：查 FnF 官方文档。

## 结构校验入口

- 离线可核对的是结构正确性：模板可解析、资源类型存在于官方目录、必填属性齐全、枚举取值在 schema 允许范围内、`Ref`/`Fn::GetAtt` 目标已声明且属性名在对应类型的输出列表中。
- 必填属性与枚举取值按[创建与更新流程](knowledge://clouds/aliyun/products/fnf/flow-create.md)与[查询与复用已有流程](knowledge://clouds/aliyun/products/fnf/flow-query.md)核对；`Fn::GetAtt` 输出名两套体系与先创建后查询的依赖排序也在查询专题对照。

## 在线校验与临时失败处理

- ROS `ValidateTemplate` 可确认模板通过云端校验，前提是 ROS API 元数据与网络可用。
- 元数据临时不可用或 DNS 解析失败属临时故障，不是 API 不受支持：如实报告临时失败，说明仅完成离线结构校验，改用离线知识继续。在线校验不可用时不得宣称已通过。

## 校验边界

- 离线结构校验通过仅证明模板结构与引用正确，不代表流程存在性、角色权限、服务开通、部署或运行时健康已验证；不得据此宣称部署成功。
