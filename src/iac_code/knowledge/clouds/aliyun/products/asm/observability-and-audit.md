# 日志、监控、追踪与审计的启用

本页说明 `ALIYUN::ASM::ServiceMesh` 可观测与审计能力的启用条件、依赖顺序和排查要点，属性依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-asm-servicemesh#concept-2021059)。

## 先开通云服务，再写模板开关

- `EnableAudit`（网格审计）要求先开通阿里云日志服务 SLS；`Tracing`（链路追踪）要求先开通阿里云链路追踪服务。开通是云端前置动作，不是模板属性，仅写字段不能替代。
- `KialiEnabled`（网格拓扑）要求先启用 Prometheus 监控，依赖顺序：监控 → 拓扑。

## 访问日志与控制面日志

- `AccessLogEnabled`（boolean，默认 `false`）是访问日志开关；`AccessLogFile`（string）是另一机制：`""` 关闭、`/dev/stdout` 输出到标准输出。两者是不同开关，不得混用或以为写一个等于另一个；排查“日志没出来”先确认用的是哪套开关及其取值。
- `AccessLogFormat` 自定义访问日志格式，须为 JSON 字符串，且仅在启用访问日志后可用；`AccessLogProject` 指定承接访问日志的 SLS Project。
- Envoy gRPC 日志服务（ALS）是独立通道：`AccessLogServiceEnabled` 开关、`AccessLogServiceHost` 服务地址、`AccessLogServicePort` 端口（0–65535），指向自建 ALS 接收端时才配置，与 SLS 访问日志是不同链路。
- 控制面日志由 `ControlPlaneLogEnabled` 开关与 `ControlPlaneLogProject`（SLS Project）配置，用于排查控制面配置下发问题，与数据面访问日志分开判断。

## Prometheus 监控与网格拓扑

- `Telemetry`（boolean）是 Prometheus 监控总开关，官方推荐使用托管 Prometheus。
- `CustomizedPrometheus` 仅表示改用自建 Prometheus，须配合 `PrometheusUrl` 提供自建系统地址；前者决定“是否监控”，后者决定“用谁的监控系统”，两者别混为一谈。

## 链路追踪

- `Tracing` 启用链路追踪（前置见上）；`TraceSampling` 为采样百分比，按流量规模与成本权衡。
- `CustomizedZipkin` 表示使用自建 Zipkin 系统，否则走托管链路追踪；选择自建时确认接收端可达。

## 网格审计

- `EnableAudit` 启用审计；`AuditProject` 指定审计用 SLS Project，默认 `mesh-log-{meshId}`，复用既有 Project 时显式指定。
- 日志相关字段的完整行为以[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-asm-servicemesh#concept-2021059)为准。
