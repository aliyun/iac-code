# 核对 GWLB 字段与官方 schema

本页说明何时必须查官方 schema、使用哪些入口，以及离线摘录不完整时的采信边界。

## 何时查询

- 使用 `HealthCheckConfig`、`ConnectionDrainConfig`、`Servers`、`Tags` 等复杂结构，或需要比较 `3TCH`、`2TCH`、`Ip` 等释义不完整的取值时。
- 需要完整字段、嵌套结构、输出属性、允许值、字符集、版本或地域差异时。
- 产品页或专题明确标注“摘录未给出”“释义截断”或两个来源冲突时。
- 需要确认 `Ref` 对 `ALIYUN::GWLB::ServerGroup` 资源的返回值，或确认 GWLB 实例是否有官方 ROS 资源类型时。

## 查询入口

- [`ALIYUN::GWLB::ServerGroup` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-gwlb-servergroup)
- [`ALIYUN::GWLB::Listener` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-gwlb-listener)
- [GWLB 产品概念与适用场景](https://help.aliyun.com/zh/slb/gateway-based-load-balancing-gwlb/product-overview/what-is-gateway-load-balancer-gwlb/)
- 需要机器可读 schema 时，使用 ROS 的资源类型查询入口（如 `ROS/GetResourceType`），并指定 `ResourceType=ALIYUN::GWLB::Listener` 或 `ResourceType=ALIYUN::GWLB::ServerGroup`。
- 通用 ROS 函数、条件、参数元数据或模板结构问题，转读 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md) 或 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)。

## 采信边界

- 已核对的官方 URL 和摘录可作为可核对来源；URL 记录出处，不要求为了采用已核实内容而访问网络。
- 摘录只给出部分取值或样例时，只能称“已核对摘录可见”或“常见示例”，完整枚举和校验以官方资源定义或 schema 查询返回为准。
- 无法取得或核对官方结果时，明确说明未确认；不要用记忆、第三方博客、API/SDK 参数或非官方资料替代官方 schema。
- 字段名、嵌套层级、输出清单和适用条件必须与结论对应的官方来源核对；证据不全时给出查询入口，不在正文推断缺失细节。
- 本页结论用于模板设计与配置判断，不代表云端库存、权限、部署结果或运行状态。
