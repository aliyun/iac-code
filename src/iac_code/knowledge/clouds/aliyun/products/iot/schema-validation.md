# 查询资源 Schema 与校验模板

返回[物联网平台 IoT 入口](knowledge://clouds/aliyun/products/iot/iot.md)。本页是编排 `ALIYUN::IOT::Device`、`ALIYUN::IOT::Rule` 等 IOT 资源时查证字段与校验模板的按需流程；字段结论本身见[注册设备与身份管理](knowledge://clouds/aliyun/products/iot/device-registration.md)与[数据流转规则与设备联动](knowledge://clouds/aliyun/products/iot/rule-forwarding.md)。

## 工具选择

- **先看工具清单再调用**：环境可能只提供 `aliyun_api_doc`、`aliyun_doc_search`，不一定提供 `aliyun_api`。工具不存在时不调用、不重试，直接使用离线已核实知识，并声明哪些字段未在线核实。
- **分清 API 元数据与资源 schema**：`aliyun_api_doc(product="ros", action="GetResourceType")` 按 `product`/`action` 返回该 API 的元数据，不是 `ALIYUN::IOT::Device` 等资源的属性清单。资源属性、必填性与输出以各专题内的官方资源文档链接为准；提供 `aliyun_api` 时用 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})` 取资源 schema。

## 查询顺序与重试

- **离线优先**：入口与专题已核实的字段可直接使用，页内官方链接是出处记录，不要求再联网打开；`web_fetch` 等通用网页抓取工具与 `aliyun_doc_search` 一样受此约束，不要为已覆盖字段抓取官方页面或重复文档搜索。只有专题未覆盖、或需确认可能随产品变化的内容（如地域列表、枚举）时才在线查证。
- **查询顺序**：入口页与专题已核实约束 → 专题内官方资源文档链接（出处） → 有 `aliyun_api` 时在线调 `GetResourceType` 补未覆盖字段 → `aliyun_doc_search` 查产品文档（ROS 传 `category_id=28850`）。只有 `aliyun_api_doc` 时用它确认 API 调用方式，资源字段仍以官方资源文档为准。
- **重试**：元数据临时不可用时短暂等待后原样重试一次；仍失败则如实报告临时故障，改用已核实的离线知识继续，不据此断定 API 或资源不受支持，也不循环等待或反复重试同一查询。域名解析失败等网络错误属环境无外网，不是参数错误，也不代表资源不受支持：不再重试、不换关键词重复搜索，直接离线完成并声明哪些字段未在线核实。

## 模板校验

- 提供 `aliyun_api` 时用 `aliyun_api(product="ros", action="ValidateTemplate", params={"TemplateURL": "<模板文件路径>"})` 校验（支持当前工作目录内本地文件路径），失败则分析错误、查 schema 修复重试，最多 5 轮。
- 工具缺失或网络受限时不重试，改为离线核对（JSON 可解析；资源类型、参数命名、属性与输出的引用绑定同任务要求逐项一致）并声明 `ValidateTemplate` 未执行。
- 未实际执行的校验不得宣称已通过；离线或语法校验通过只证明结构与引用可解析，不代表云端库存、权限、部署结果或运行时健康。
