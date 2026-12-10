# 边缘安全加速 ESA（Edge Security Acceleration）

ESA 将加速与安全防护能力下沉到边缘节点。本页是 ESA 边缘配置资源的 ROS 入口，覆盖两类资源：`ALIYUN::ESA::Kv` 在边缘命名空间中写入键值记录，`ALIYUN::ESA::Page` 创建自定义响应页面。字段与约束依据官方 ROS 资源定义（[Kv](https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-kv)、[Page](https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-page)）。

## 核心选型

| 业务场景 | 资源类型 | 会影响选择的条件 | 专题 |
| --- | --- | --- | --- |
| 按 key 在边缘存储配置、开关或文本内容，供边缘逻辑按 key 读取 | `ALIYUN::ESA::Kv` | 必须提供已存在的命名空间；键名有官方格式约束；过期字段语义须先核实 | [写入与复用边缘键值记录](knowledge://clouds/aliyun/products/esa/edge-kv-write.md) |
| 向访问者返回自定义响应内容（HTML 页面或 JSON 报文） | `ALIYUN::ESA::Page` | 无已核实外部前置资源；`ContentType` 仅支持官方枚举中的两类内容 | [创建自定义响应页面](knowledge://clouds/aliyun/products/esa/custom-response-page.md) |

## 关键约束与操作判断

- **Kv 的命名空间是模板外部前置依赖**：`Namespace` 须填已存在的命名空间名称，且与创建时指定的名称一致。复用已有命名空间与同栈创建怎么选、同栈创建前必须确认的资源类型问题，见 [Kv 专题](knowledge://clouds/aliyun/products/esa/edge-kv-write.md)。
- **Page 可独立创建**，无已核实的外部前置资源；`ContentType` 官方枚举仅 `text/html`、`application/json`，其他内容类型需求该资源无法满足。页面内容的 Base64 编码要求、输出边界等取值判断见 [Page 专题](knowledge://clouds/aliyun/products/esa/custom-response-page.md)。
- **两类资源相互独立**：官方资料未给出属性级依赖或固有创建顺序，同一模板中各自独立声明，不要虚构跨资源 `Ref` 依赖。`DependsOn` 仅在存在真实创建顺序、且属性引用形成的隐式依赖无法表达时使用，指向已声明资源的逻辑 ID（通用 ROS 语义）。
- **Kv 的过期字段与容量描述在离线摘要中错位**：启用 `Expiration` / `ExpirationTtl` 或依赖内容大小上限前，先核对官方 schema，细节与核实入口见 [Kv 专题](knowledge://clouds/aliyun/products/esa/edge-kv-write.md)。
- 模板中的环境开关、条件部署与参数枚举属于场景设计，不构成产品限制；产品级取值约束以官方资源 schema 为准。ROS 模板通用结构、函数与条件部署另见 [ROS 模板指南](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 核对与校验

- 字段未覆盖或标注待核实时，先读对应专题所引官方资源文档，再按 [校验 ESA 资源 schema 与模板](knowledge://clouds/aliyun/products/esa/schema-verification.md) 查询 ROS schema；查询失败或工具不可用时的降级处理见该专题。
- 离线校验只证明语法与结构，不证明命名空间存在性、账号权限、配额或云端可部署性；环境提供工具时的云端模板校验方式与边界见同一校验专题。

## 官方依据

- `ALIYUN::ESA::Kv`：[ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-kv)
- `ALIYUN::ESA::Page`：[ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-page)
- 命名空间创建资料：[官方文档](https://help.aliyun.com/document_detail/2850317.html)
