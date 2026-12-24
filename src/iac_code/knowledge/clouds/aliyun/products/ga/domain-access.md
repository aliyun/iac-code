# 配置 CNAME 加速域名

返回[阿里云全球加速 GA 选型指南](knowledge://clouds/aliyun/products/ga/ga.md)。

## 何时采用

标准型 GA 支持 EIP、Anycast EIP 和 CNAME 接入，基础型仅支持 EIP。因此，只有选择标准型并希望通过自有域名接入时，才需要 `ALIYUN::GA::Domain`；直接使用加速 IP 的业务不要额外创建域名资源。[接入方式与实例类型](https://help.aliyun.com/zh/ga/product-overview/what-is-global-accelerator)

`Domain` 负责 GA 侧的加速域名及其实例关联。完整业务链路仍需要加速实例、接入配置、监听、终端节点组和源站；权威 DNS 中的 CNAME 记录是另一项配置，不能因 ROS 资源创建成功就假定域名已解析到 GA。

## 字段与更新边界

依据 [ROS `ALIYUN::GA::Domain`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-domain)：

- `Properties.AcceleratorIds`：必填 `List`，关联的 GA 实例 ID 列表；当前资料约束为 **1–50 个 ID**。整体引用列表参数时，求值结果必须仍是列表，不要改成单个 ID 或逗号拼接字符串。
- `Properties.Domain`：必填 `String`，待添加的加速域名。资料未给出完整格式枚举时，不自行增加正则、后缀白名单或协议约束。
- 两个属性均**不允许更新**。需要变更时按当前 Schema 和资源替换行为评估影响，不要设计为静默改绑。
- 当前 ROS 资料列出的 `Fn::GetAtt` 输出为 `AcceleratorIds` 和 `Domain`。不要把其他 API 的返回字段直接当作 ROS 输出；CNAME 解析值须从实际 GA 查询结果取得。
- 条件创建该资源时，引用它的输出也应使用一致的条件，避免跳过创建后仍求值。

[OpenAPI `CreateDomain`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-createdomain) 将请求参数 `Domain` 限定为主域名，`example.com` 是官方示例而非校验白名单。ROS 页面未展开这条约束时，应通过当前 Schema 和产品文档再确认，不要把子域名或泛域名视为已获支持。

## 复用已有资源或同栈创建

- **复用已有 GA 实例**：`AcceleratorIds` 使用调用方提供的列表或真实查询结果，并确认实例存在、类型和接入方式符合 CNAME 方案。
- **同栈创建 GA 实例**：用当前 Schema 确认的实例 ID 属性构造列表引用，使依赖关系显式可追踪；不要硬编码尚未创建的 ID。
- **域名已在 GA 中存在**：先通过 GA 域名查询 API 核对实际实例关联，再决定复用、导入或调整方案。`CreateDomain` 明确同一个加速域名不能重复关联同一个实例；不要盲目重复声明，也不要为绕过冲突擅改域名。
- **配置 DNS**：从实际 GA 查询结果取得 CNAME，在域名所在的权威 DNS 服务商处配置记录。使用阿里云 DNS 时可参考[添加 CNAME 记录](https://help.aliyun.com/zh/dns/add-a-cname-record-for-domain-name-resolution)；记录值不能猜测。

## 创建前后的易错边界

1. **域名查询不能替代链路校验**：GA 实例、监听和源站仍须分别通过[运行时可用性查询](knowledge://clouds/aliyun/products/ga/availability.md)及资源校验；域名可查不代表底层加速链路可用。
2. **中国内地 Web 业务**：按[域名管理说明](https://help.aliyun.com/zh/ga/user-guide/add-and-manage-accelerated-domain-names)检查 ICP 备案及线路要求；TCP、UDP 与 HTTP、HTTPS 的要求不同，不统一套用。
3. **变更不可更新属性**：规划新关联、DNS 切换和旧资源清理顺序，避免访问中断；不要假定可以无中断原地修改。
4. **按实际状态处理冲突**：先核对域名与实例关联、实例是否存在以及权威 DNS 记录，再修正依赖；不把临时 API 故障当成域名可创建，也不盲目重试或更换无关字段。
5. **分别核对资源与解析状态**：GA 域名存在不代表权威 DNS 已生效；排查访问失败时分别检查 GA 配置、DNS 记录、监听及源站。
