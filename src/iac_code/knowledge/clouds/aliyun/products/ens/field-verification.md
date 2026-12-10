# 字段核实与查询入口

本页给出 ENS 字段证据不足时的查询顺序、工具选择与临时失败兜底，适用于 `ALIYUN::ENS::Instance` 与 `DATASOURCE::ENS::Instance`。

## 何时不必再查

主入口与专题已覆盖的必填属性、取值约束与输出清单，来自离线提供的官方 ROS 资源目录与 GetResourceType 属性摘要。无冲突、无影响使用的截断时，直接据此设计与配置，不再发起确认性在线查询。

## 何时必须核实

- 摘要未覆盖的字段、嵌套子字段、版本差异，或与本页结论冲突。
- 截断描述影响必填语义或启用条件，各专题已逐条标注。
- 区域取值、目标区域可用规格与镜像、`Quantity` 与 `SystemDiskSize` 的范围、列表或对象输出的子路径、ENS 网络侧资源类型。

## 查询顺序与工具选择

1. 先读主入口与相关专题的离线摘要。
2. 需要精确 schema 时查 `GetResourceType`，并指定目标 `ResourceType`（`ALIYUN::ENS::Instance` 或 `DATASOURCE::ENS::Instance`）：工具清单含 `aliyun_api` 时用 `aliyun_api`（product `ros`，action `GetResourceType`，参数 `ResourceType`）；否则用 `aliyun_api_doc`（product `ROS`，action `GetResourceType`）。
3. 语义与用法确认用 `aliyun_doc_search`，或直接读官方资源定义；URL 只记录出处，不需要网络访问。
4. ENS 侧能力（区域、规格、镜像、网络）从 [ENS 产品文档](https://help.aliyun.com/zh/ens/) 与 ROS 的 ENS 资源目录入手。证据不全时给出查询入口，不在正文推断缺失细节。

## 临时失败与能力边界

- 元数据临时不可用、文档搜索域名解析失败等临时故障：短暂等待后把同一调用重试一次；仍失败则如实报告临时失败，改用离线摘要继续，并列出未能在线核实的字段。不要把临时失败当作 API 不支持，也不要循环重试或换参数、换 action 反复试探。
- 离线或隔离环境中网络工具可能整体不可用，直接依据离线知识完成设计，并标注未核实项。
- 工具清单只有 `aliyun_api_doc`/`aliyun_doc_search` 而没有 `aliyun_api` 时，无法执行在线 `ValidateTemplate`，只能本地校验并明示未做在线校验。
- 库存、权限、可部署性与运行时健康不在字段核实范围内，需另行验证。
- 通用 ROS 模板语法（函数合法目标、伪参数、`Parameters`/`Outputs` 的元数据字段等）不属于 ENS 产品知识，按 ROS 官方模板语法文档核对。

## 官方出处

- `ALIYUN::ENS::Instance`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-ens-instance#concept-1917821
- `DATASOURCE::ENS::Instance`：https://help.aliyun.com/zh/ros/developer-reference/datasource-ens-instance
