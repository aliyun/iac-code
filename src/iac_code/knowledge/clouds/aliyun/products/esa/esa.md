# 边缘安全加速 ESA（Edge Security Acceleration）

ESA 将加速与安全防护能力下沉到边缘节点。本页是 ESA 边缘配置资源的 ROS 入口，覆盖两类资源：`ALIYUN::ESA::Kv` 在边缘命名空间中写入键值记录，`ALIYUN::ESA::Page` 创建自定义响应页面。字段与约束依据官方 ROS 资源定义（[Kv](https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-kv)、[Page](https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-page)）。

## 核心选型

| 业务场景 | 资源类型 | 专题 |
| --- | --- | --- |
| 按 key 在边缘存储配置、开关或文本内容，供边缘逻辑按 key 读取 | `ALIYUN::ESA::Kv` | [写入与复用边缘键值记录](knowledge://clouds/aliyun/products/esa/edge-kv-write.md) |
| 向访问者返回自定义响应内容（HTML 页面或 JSON 报文） | `ALIYUN::ESA::Page` | [创建自定义响应页面](knowledge://clouds/aliyun/products/esa/custom-response-page.md) |

## 关键约束与操作判断

- **Kv 的命名空间是模板外部前置依赖**：`Namespace` 须填已存在的命名空间名称，且与创建时指定的名称一致。复用已有命名空间与同栈创建怎么选、同栈创建前必须确认的资源类型问题，见 [Kv 专题](knowledge://clouds/aliyun/products/esa/edge-kv-write.md)。
- **Page 可独立创建**，无已核实的外部前置资源；`ContentType` 官方枚举仅 `text/html`、`application/json`，其他内容类型需求该资源无法满足。页面内容的 Base64 编码要求、输出边界等取值判断见 [Page 专题](knowledge://clouds/aliyun/products/esa/custom-response-page.md)。
- **两类资源相互独立**：官方资料未给出属性级依赖或固有创建顺序，同一模板中各自独立声明，不要虚构跨资源 `Ref` 依赖。`DependsOn` 仅在存在真实创建顺序、且属性引用形成的隐式依赖无法表达时使用，指向已声明资源的逻辑 ID（通用 ROS 语义）。
- **Kv 的过期字段与容量描述在离线摘要中错位**：启用 `Expiration` / `ExpirationTtl` 或依赖内容大小上限前，先核对官方 schema，细节与核实入口见 [Kv 专题](knowledge://clouds/aliyun/products/esa/edge-kv-write.md)。
- 模板中的环境开关、条件部署与参数枚举属于场景设计，不构成产品限制；产品级取值约束以官方资源 schema 为准。ROS 模板通用结构、函数与条件部署另见 `knowledge://clouds/aliyun/products/ros/ros-template.md`。

## 证据不全时的查询入口

先读对应专题所引官方资源文档（[Kv](https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-kv)、[Page](https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-page)）。仍未覆盖或标注待核实的字段，用 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})` 查询官方 schema；文档检索用 `aliyun_doc_search(keywords="<资源类型或主题>", category_id=28850)`，仅暴露 `aliyun_api_doc` 等文档查询工具时用其核对官方文档。查询失败或工具不可用不表示 API 或资源不受支持：退回本页与所记官方来源做离线核对，如实说明未核实字段与核实局限，不编造字段值，未确认的字段不写入模板。

## 验证边界

本入口与专题仅支撑模板生成与离线校验；离线校验通过只证明语法与结构，不证明命名空间存在性、账号权限、配额或云端可部署性。环境提供 `aliyun_api` 时，可另用 `action="ValidateTemplate"`（`TemplateURL` 支持工作目录内本地文件路径，避免把大模板内容直接作为参数传递）做云端模板校验；工具不可用时仅做离线校验并如实说明。部署前按对应专题的依赖说明另行确认。
